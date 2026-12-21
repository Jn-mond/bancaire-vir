"""Jeu d'essai commun aux tests de la chaîne (lots 3 et 4).

État initial (comptes, calendrier T2, paramètres), remises pain.001 de test
et lancement de la chaîne. Date de traitement de référence : mercredi
2 décembre 2026. La fixture `etat` qui monte cet état est dans conftest.py.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from conftest import RACINE
from virsepa import enregistrements as e
from virsepa import generateur
from virsepa.chaine import executer, generation_courante, initialiser, lire
from virsepa.generateur import Lot, Remise, Transaction

XSD = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"
J = date(2026, 12, 2)  # mercredi, jour ouvrable T2
DONNEUR = "SAS MAISON VERDIER ET FILS"
IBAN_DONNEUR = "FR1420041010050500013M02606"
IBAN_CLOS = "FR7630006000011234567890189"
IBAN_BLOQUE = "FR7630004000031234567890143"
BENEF_DE = "DE89370400440532013000"
BENEF_BE = "BE68539007547034"


def etat_initial(dossier: Path) -> Path:
    initialiser(
        dossier,
        comptes=[
            {"CPT-IBAN": IBAN_DONNEUR, "CPT-STATUT": "O", "CPT-SOLDE": Decimal("10000.00"),
             "CPT-DECOUVERT": Decimal("0"), "CPT-TITULAIRE": DONNEUR},
            {"CPT-IBAN": IBAN_CLOS, "CPT-STATUT": "C", "CPT-SOLDE": Decimal("0"),
             "CPT-DECOUVERT": Decimal("0"), "CPT-TITULAIRE": "SARL ANCIENNE ENSEIGNE"},
            {"CPT-IBAN": IBAN_BLOQUE, "CPT-STATUT": "B", "CPT-SOLDE": Decimal("500.00"),
             "CPT-DECOUVERT": Decimal("0"), "CPT-TITULAIRE": "SCI LES TERRASSES DE LA MARNE"},
        ],
        parametres={"PRM-FIN-ADR-NS": 0, "PRM-DUREE-MSG": 30, "PRM-DUREE-DOUBLON": 30,
                    "PRM-HORIZON": 365},
        calendrier=(date(2026, 11, 1), date(2028, 12, 31)),
    )
    return dossier


def tx(e2e, montant, iban=BENEF_DE, nom="MULLER GMBH", **autres) -> Transaction:
    return Transaction(e2e, montant, iban, nom, **autres)


def remise(*transactions, msg_id="VIR-2026-12-02-0001", iban=IBAN_DONNEUR,
           date_execution=J, adresse=None) -> bytes:
    lot = Lot("LOT-01", date_execution, DONNEUR, iban, list(transactions),
              bic_donneur="TRNVFRP0", adresse_donneur=adresse)
    return generateur.vers_xml(Remise(msg_id, [lot], DONNEUR))


def lancer(etat, tmp_path, xml, jour=J, nom="run1", **options):
    return executer(etat, jour, xml, tmp_path / nom, XSD, **options)


def solde(etat, iban=IBAN_DONNEUR) -> Decimal:
    comptes = lire(etat / generation_courante(etat) / "VIRCPT.dat", e.VIRCPT)
    return next(c["CPT-SOLDE"] for c in comptes if c["CPT-IBAN"] == iban)


def motifs(cr):
    return [(r["REJ-NIVEAU"], r["REJ-CODE-ISO"], r["REJ-REGLE"]) for r in cr.rejets]
