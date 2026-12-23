"""RG-02 : toute remise lisible est retenue, même rejetée en entier à l'entrée.

L'adaptateur transmet à PGVIRCTL l'identifiant et l'émetteur de la remise reçue
(fichier VIRRCU, ADR 0010). L'émetteur est le compte débité du premier lot,
même quand ce lot est rejeté avant le moteur COBOL.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from jeu_essai import BENEF_BE, DONNEUR, IBAN_BLOQUE, IBAN_DONNEUR, J, lancer, motifs, remise, solde, tx
from virsepa import enregistrements as e
from virsepa import generateur
from virsepa.chaine import generation_courante, lire
from virsepa.generateur import Lot, Remise

JEUDI = date(2026, 12, 3)
MSG_ID = "VIR-2026-12-02-0001"
BANQUE_INCONNUE = "NL91ABNA0417164300"


def lot(nom, iban, *transactions, **autres) -> Lot:
    return Lot(nom, J, DONNEUR, iban, list(transactions), bic_donneur="TRNVFRP0", **autres)


def xml(*lots, msg_id=MSG_ID, **autres) -> bytes:
    return generateur.vers_xml(Remise(msg_id, list(lots), DONNEUR, **autres))


def remises_retenues(etat) -> list[tuple[str, str]]:
    return [(m["MSG-ID"], m["MSG-EMETTEUR"])
            for m in lire(etat / generation_courante(etat) / "VIRMSG.dat", e.VIRMSG)]


REJETEES = {
    "nombre faux (RG-03, fichier)": xml(lot("L1", IBAN_DONNEUR, tx("E1", "10.00")), nb_tx_declare=9),
    "total faux (RG-03, seul lot)": xml(lot("L1", IBAN_DONNEUR, tx("E1", "10.00"), total_declare="9.00")),
    "banque inconnue (RG-22)": remise(tx("E1", "10.00", BANQUE_INCONNUE)),
}


@pytest.mark.regle("RG-02", "RG-03", "RG-22")
@pytest.mark.parametrize("rejetee", REJETEES.values(), ids=REJETEES.keys())
def test_renvoi_sous_le_meme_identifiant_d_une_remise_rejetee_en_entier(etat, tmp_path, rejetee):
    cr = lancer(etat, tmp_path, rejetee)
    assert cr.code_retour == 4 and cr.emis == [] and len(cr.pain002) == 1
    assert remises_retenues(etat) == [(MSG_ID, IBAN_DONNEUR)]
    corrigee = remise(tx("E1", "10.00"))
    cr = lancer(etat, tmp_path, corrigee, jour=JEUDI, nom="renvoi")
    assert motifs(cr) == [("F", "AM05", "RG-02")] and solde(etat) == Decimal("10000.00")
    assert len(remises_retenues(etat)) == 1
    # Sous un nouvel identifiant, la même remise passe.
    cr = lancer(etat, tmp_path, remise(tx("E1", "10.00"), msg_id="NOUVEAU"), jour=JEUDI, nom="nouveau")
    assert cr.code_retour == 0 and solde(etat) == Decimal("9990.00")


@pytest.mark.regle("RG-02")
def test_apres_la_periode_de_conservation(etat, tmp_path):
    lancer(etat, tmp_path, REJETEES["nombre faux (RG-03, fichier)"])
    dernier, premier = date(2027, 1, 1), date(2027, 1, 4)  # 30 jours après, puis 33
    cr = lancer(etat, tmp_path, remise(tx("E1", "10.00")), jour=dernier, nom="a30")
    assert motifs(cr) == [("F", "AM05", "RG-02")]
    cr = lancer(etat, tmp_path, remise(tx("E1", "10.00")), jour=premier, nom="a33")
    assert cr.rejets == [] and len(cr.emis) == 1


@pytest.mark.regle("RG-02")
def test_meme_identifiant_d_un_autre_emetteur(etat, tmp_path):
    lancer(etat, tmp_path, xml(lot("L1", IBAN_BLOQUE, tx("E1", "10.00")), nb_tx_declare=9))
    cr = lancer(etat, tmp_path, remise(tx("E1", "10.00")), jour=JEUDI, nom="autre")
    assert cr.code_retour == 0 and len(cr.emis) == 1
    assert remises_retenues(etat) == [(MSG_ID, IBAN_BLOQUE), (MSG_ID, IBAN_DONNEUR)]


@pytest.mark.regle("RG-02", "RG-03")
@pytest.mark.parametrize("premier", [
    lot("L1", IBAN_BLOQUE, tx("A1", "5.00"), nb_tx_declare=9),
    lot("L1", IBAN_BLOQUE, tx("A1", "5.00", BANQUE_INCONNUE)),
], ids=["lot rejeté", "virements sans banque connue"])
def test_emetteur_du_premier_lot_meme_rejete(etat, tmp_path, premier):
    """Le premier lot, d'un autre compte, est écarté avant PGVIRCTL et le second
    est payé. Le client corrige le premier et renvoie tout, références
    changées : RG-14 ne voit rien, seule RG-02 évite de payer deux fois."""
    cr = lancer(etat, tmp_path, xml(premier, lot("L2", IBAN_DONNEUR, tx("B1", "100.00"))))
    assert len(cr.emis) == 1 and solde(etat) == Decimal("9900.00")
    cr = lancer(etat, tmp_path, xml(lot("L1", IBAN_BLOQUE, tx("A2", "5.00")),
                                    lot("L2", IBAN_DONNEUR, tx("B2", "100.00", BENEF_BE))),
                jour=JEUDI, nom="renvoi")
    assert motifs(cr) == [("F", "AM05", "RG-02")]
    assert solde(etat) == Decimal("9900.00")


@pytest.mark.regle("RG-01", "RG-02")
@pytest.mark.parametrize("illisible", [
    remise(tx("E1", "10.00"))[:-20],
    remise(tx("E1", "10.00")).replace(b"<PmtMtd>TRF<", b"<PmtMtd>ZZZ<"),
], ids=["XML coupé", "hors schéma"])
def test_fichier_non_conforme_au_schema_pas_retenu(etat, tmp_path, illisible):
    """Ce n'est pas une remise : ses identifiants ne sont pas sûrs. Le client
    peut renvoyer le fichier corrigé sous le même identifiant."""
    cr = lancer(etat, tmp_path, illisible)
    assert motifs(cr) == [("F", "FF01", "RG-01")] and remises_retenues(etat) == []
    cr = lancer(etat, tmp_path, remise(tx("E1", "10.00")), jour=JEUDI, nom="corrige")
    assert cr.code_retour == 0 and len(cr.emis) == 1


@pytest.mark.regle("RG-02", "RG-21")
def test_coupure_avant_validation_ne_retient_rien(etat, tmp_path):
    rejetee = REJETEES["nombre faux (RG-03, fichier)"]
    lancer(etat, tmp_path, rejetee, nom="coupe", arret_avant="STEP060")
    assert remises_retenues(etat) == []
    lancer(etat, tmp_path, rejetee, nom="relance")
    assert remises_retenues(etat) == [(MSG_ID, IBAN_DONNEUR)]
