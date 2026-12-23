"""Conservation de l'argent sur plusieurs jours de traitement.

Hypothesis tire des semaines entières : remises renvoyées, virements en
double, dates futures, jours manqués, provision insuffisante, devises et IBAN
refusés, coupures avant la validation. Le test tient ses propres comptes, à
partir des seuls messages envoyés et sans rien reprendre du moteur :

  - l'argent débité d'un compte égale ce que les pacs.008 envoient à la place ;
  - aucun virement n'est payé deux fois ;
  - tout virement reçu finit payé, rejeté ou en attente, et un seul des trois.
"""

from __future__ import annotations

import tempfile
from collections import Counter
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from lxml import etree

from jeu_essai import BENEF_BE, BENEF_DE, IBAN_DONNEUR, etat_initial, lancer, remise, solde, tx
from virsepa import enregistrements as e
from virsepa.chaine import generation_courante, lire

NS = {"p": "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"}
JOURS = [date(2026, 12, n) for n in range(1, 15)]

virements = st.tuples(
    st.sampled_from([f"FAC-{n}" for n in range(6)]),
    st.sampled_from(["0.01", "100.00", "2500.55", "6000.00"]),
    st.sampled_from([BENEF_DE, BENEF_BE, BENEF_BE, "DE89370400440532013001"]),  # le dernier a une clé fausse
    st.sampled_from(["EUR", "EUR", "EUR", "USD"]),
)
journees = st.lists(
    st.tuples(
        st.booleans(),                                       # une remise ce jour-là ?
        st.lists(virements, min_size=1, max_size=4),
        st.sampled_from(JOURS),                              # date d'exécution demandée
        st.integers(0, 3),                                   # MsgId, parfois déjà utilisé
        st.sampled_from([None, None, None, "STEP040", "STEP060"]),  # coupure, puis relance
    ), min_size=2, max_size=6)


@pytest.mark.regle("RG-02", "RG-14", "RG-15", "RG-16", "RG-20", "RG-21")
@settings(max_examples=40, deadline=None)
@given(journees, st.sets(st.integers(0, len(JOURS) - 1), min_size=6, max_size=6))
def test_pas_un_centime_perdu_ni_paye_deux_fois(semaine, rangs):
    with tempfile.TemporaryDirectory() as dossier:
        travail = Path(dossier)
        etat = etat_initial(travail / "etat")
        payes: list[tuple[str, str, Decimal]] = []
        nb_recus = nb_rejetes = 0
        en_attente: list[dict] = []
        for n, ((avec_remise, contenu, demandee, msg, coupure), rang) in enumerate(
                zip(semaine, sorted(rangs), strict=False)):
            xml = None
            if avec_remise:
                xml = remise(*(tx(ref, montant, iban, devise=devise) for ref, montant, iban, devise in contenu),
                             msg_id=f"MSG-{msg}", date_execution=demandee)
                nb_recus += len(contenu)
            avant = solde(etat)
            if coupure:
                interrompue = lancer(etat, travail, xml, jour=JOURS[rang], nom=f"coupe{n}", arret_avant=coupure)
                assert interrompue.generation is None and solde(etat) == avant
            cr = lancer(etat, travail, xml, jour=JOURS[rang], nom=f"jour{n}")
            assert cr.code_retour in (0, 4), cr.journal

            envoyes = []
            if cr.pacs008:
                message = etree.parse(str(cr.pacs008))
                envoyes = [(v.findtext(".//p:EndToEndId", namespaces=NS),
                            v.findtext("p:CdtrAcct/p:Id/p:IBAN", namespaces=NS),
                            Decimal(v.findtext("p:IntrBkSttlmAmt", namespaces=NS)))
                           for v in message.iterfind(".//p:CdtTrfTxInf", NS)]
                assert {v.text for v in message.iterfind(".//p:DbtrAcct/p:Id/p:IBAN", NS)} == {IBAN_DONNEUR}
            assert avant - solde(etat) == sum((m for *_, m in envoyes), Decimal(0))
            assert solde(etat) >= 0
            payes += envoyes
            nb_rejetes += sum(r["REJ-NB-TX"] for r in cr.rejets)
            en_attente = lire(etat / generation_courante(etat) / "VIRATT.dat", e.VIRTRN)

        assert [v for v, fois in Counter(payes).items() if fois > 1] == []
        assert nb_recus == len(payes) + nb_rejetes + len(en_attente)
        assert solde(etat) == Decimal("10000.00") - sum((m for *_, m in payes), Decimal(0))
