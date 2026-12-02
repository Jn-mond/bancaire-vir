"""Lot 3 : chaîne complète, de la remise pain.001 à l'imputation.

Chaque test monte un état initial (comptes, calendrier T2, paramètres),
dépose une remise et lance la chaîne VIRADPIN -> VIRCTL -> VIRIMP -> VIRBCL,
puis vérifie rejets, virements émis, soldes et générations de fichiers.
Date de traitement de référence : mercredi 2 décembre 2026.
"""

from __future__ import annotations

import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from conftest import RACINE
from virsepa import enregistrements as e
from virsepa import generateur
from virsepa.chaine import executer, generation_courante, initialiser, lire
from virsepa.generateur import Adresse, Lot, Remise, Transaction

XSD = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"
J = date(2026, 12, 2)  # mercredi, jour ouvrable T2
DONNEUR = "SAS MAISON VERDIER ET FILS"
IBAN_DONNEUR = "FR1420041010050500013M02606"
IBAN_CLOS = "FR7630006000011234567890189"
IBAN_BLOQUE = "FR7630004000031234567890143"
BENEF_DE = "DE89370400440532013000"
BENEF_BE = "BE68539007547034"


@pytest.fixture
def etat(tmp_path) -> Path:
    dossier = tmp_path / "etat"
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


# --- Parcours nominal ---------------------------------------------------------

@pytest.mark.regle("RG-15", "RG-20")
def test_remise_conforme_imputee_et_emise(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "1250.00"), tx("E2E-0002", "89.90", BENEF_BE, "PEETERS JAN")))
    assert cr.code_retour == 0
    assert [t["TRN-E2E-ID"] for t in cr.emis] == ["E2E-0001", "E2E-0002"]
    assert all(t["TRN-DATE-EXEC"] == 20261202 for t in cr.emis)
    assert cr.rejets == []
    assert solde(etat) == Decimal("8660.10")
    assert generation_courante(etat) == "G0002"
    historique = lire(etat / "G0002" / "VIRHIS.dat", e.VIRHIS)
    assert [(h["HIS-SOLDE-AVANT"], h["HIS-SOLDE-APRES"]) for h in historique] == [
        (Decimal("10000.00"), Decimal("8750.00")), (Decimal("8750.00"), Decimal("8660.10"))]


# --- Contrôles VIRCTL -----------------------------------------------------------

@pytest.mark.regle("RG-05")
def test_devise_autre_que_euro_rejetee(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", devise="USD"), tx("E2E-0002", "50.00")))
    assert motifs(cr) == [("T", "AM03", "RG-05")]
    assert len(cr.emis) == 1 and cr.code_retour == 4


@pytest.mark.regle("RG-07")
def test_iban_beneficiaire_a_cle_fausse_rejete(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", "FR1420041010050500013M02607")))
    assert motifs(cr) == [("T", "AC01", "RG-07")]
    assert solde(etat) == Decimal("10000.00")


@pytest.mark.regle("RG-12")
def test_caractere_hors_jeu_latin_rejete(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", nom="CAFÉ DU COMMERCE")))
    assert motifs(cr) == [("T", "FF01", "RG-12")]


@pytest.mark.regle("RG-14")
def test_doublon_d_une_transaction_deja_executee(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("FAC-2026-0118", "1250.00")))
    cr = lancer(etat, tmp_path, remise(tx("FAC-2026-0118", "1250.00"), msg_id="VIR-2026-12-03-0001"),
                jour=date(2026, 12, 3), nom="run2")
    assert motifs(cr) == [("T", "AM05", "RG-14")]
    assert solde(etat) == Decimal("8750.00")


@pytest.mark.regle("RG-14")
def test_doublon_dans_la_meme_remise(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("FAC-1", "10.00"), tx("FAC-1", "10.00")))
    assert motifs(cr) == [("T", "AM05", "RG-14")]
    assert len(cr.emis) == 1


@pytest.mark.regle("RG-17")
def test_adresse_structuree_sans_ville_rejetee(etat, tmp_path):
    adresse = Adresse("S", rue="12 RUE DES TANNEURS", cp="93420", pays="FR")
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", adresse=adresse)))
    assert motifs(cr) == [("T", "RR03", "RG-17")]


@pytest.mark.regle("RG-17")
def test_adresse_non_structuree_selon_la_date_de_fin(etat, tmp_path):
    adresse = Adresse("U", pays="FR", lignes=["8 ALLEE DES PINS", "77500 CHELLES"])
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", adresse=adresse)))
    assert cr.rejets == [] and len(cr.emis) == 1
    cr = lancer(etat, tmp_path, remise(tx("E2E-0002", "100.00", adresse=adresse), msg_id="VIR-2"),
                nom="run2", fin_adresses_non_structurees=date(2026, 12, 1))
    assert motifs(cr) == [("T", "RR03", "RG-17")]


# --- Dates (RG-16) ------------------------------------------------------------------

@pytest.mark.regle("RG-16")
def test_date_passee_executee_le_jour_de_traitement(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 11, 20)))
    assert [t["TRN-DATE-EXEC"] for t in cr.emis] == [20261202]


@pytest.mark.regle("RG-16")
def test_samedi_entrepose_puis_execute_le_lundi(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 12, 5)))
    assert cr.emis == [] and cr.rejets == []
    assert [(t["TRN-ORIGINE"], t["TRN-DATE-EXEC"]) for t in cr.entreposes] == [("R", 20261207)]
    assert solde(etat) == Decimal("10000.00")
    # Vendredi 4 : pas encore échu.
    cr = lancer(etat, tmp_path, None, jour=date(2026, 12, 4), nom="run2")
    assert cr.emis == [] and len(cr.entreposes) == 1
    # Lundi 7 : sorti de l'entrepôt, imputé et émis.
    cr = lancer(etat, tmp_path, None, jour=date(2026, 12, 7), nom="run3")
    assert [(t["TRN-ORIGINE"], t["TRN-DATE-EXEC"]) for t in cr.emis] == [("E", 20261207)]
    assert cr.entreposes == []
    assert solde(etat) == Decimal("9900.00")


@pytest.mark.regle("RG-16")
def test_noel_et_lendemain_fermes(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 12, 25)))
    assert [t["TRN-DATE-EXEC"] for t in cr.entreposes] == [20261228]


@pytest.mark.regle("RG-16")
def test_date_au_dela_de_l_horizon_rejetee(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2028, 1, 10)))
    assert motifs(cr) == [("T", "DT01", "RG-16")]


# --- Imputation VIRIMP -------------------------------------------------------------

@pytest.mark.regle("RG-08")
def test_compte_debite_valide_mais_non_tenu(etat, tmp_path):
    iban_externe = generateur.iban_fr(__import__("random").Random(3))
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), iban=iban_externe))
    assert motifs(cr) == [("T", "AC01", "RG-08")]


@pytest.mark.regle("RG-09")
@pytest.mark.parametrize("iban, code", [(IBAN_CLOS, "AC04"), (IBAN_BLOQUE, "AC06")])
def test_compte_clos_ou_bloque(etat, tmp_path, iban, code):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), iban=iban))
    assert motifs(cr) == [("T", code, "RG-09")]


@pytest.mark.regle("RG-15")
def test_provision_insuffisante_sur_le_second_virement(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "6000.00"), tx("E2E-0002", "6000.00")))
    assert [t["TRN-E2E-ID"] for t in cr.emis] == ["E2E-0001"]
    assert motifs(cr) == [("T", "AM04", "RG-15")]
    assert solde(etat) == Decimal("4000.00")


# --- Remise en double et reprise (RG-02, RG-21) ---------------------------------

@pytest.mark.regle("RG-02", "RG-21")
def test_remise_deposee_deux_fois(etat, tmp_path):
    xml = remise(tx("E2E-0001", "1250.00"), tx("E2E-0002", "89.90"))
    lancer(etat, tmp_path, xml)
    cr = lancer(etat, tmp_path, xml, nom="run2")
    assert motifs(cr) == [("F", "AM05", "RG-02")]
    assert cr.rejets[0]["REJ-NB-TX"] == 2 and cr.rejets[0]["REJ-MONTANT"] == Decimal("1339.90")
    assert cr.emis == []
    assert solde(etat) == Decimal("8660.10")


@pytest.mark.regle("RG-21")
def test_reprise_apres_incident_sans_double_debit(etat, tmp_path):
    xml = remise(tx("E2E-0001", "1250.00"))
    cr = lancer(etat, tmp_path, xml, nom="incident", arret_avant="STEP050")
    assert cr.generation is None
    assert generation_courante(etat) == "G0001"
    assert solde(etat) == Decimal("10000.00")
    cr = lancer(etat, tmp_path, xml, nom="reprise")
    assert cr.code_retour == 0 and len(cr.emis) == 1
    assert solde(etat) == Decimal("8750.00")


# --- Bouclage (RG-20) -------------------------------------------------------------

@pytest.mark.regle("RG-20")
def test_bouclage_des_totaux(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(
        tx("E2E-0001", "6000.00"), tx("E2E-0002", "6000.00"),
        tx("E2E-0003", "10.00", "FR1420041010050500013M02607"),
        tx("E2E-0004", "20.00", devise="USD")))
    assert cr.etapes["STEP050"] == 0
    recus = cr.bouclage
    assert recus["entree"] == (4, Decimal("12030.00"))
    assert recus["emis"][0] + recus["entreposes"][0] + recus["rejetes"][0] == 4


@pytest.mark.regle("RG-20")
def test_bouclage_faux_arrete_la_chaine(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00")), nom="run1", arret_avant="STEP050")
    travail = tmp_path / "run1"
    (travail / "VIREMI.dat").write_bytes((travail / "VIREMI.dat").read_bytes() * 2)
    env = {"COB_LIBRARY_PATH": str(RACINE / "build")}
    for dd in ("VIRTRN", "VIREMI", "VIRATT", "VIRREJC", "VIRREJI"):
        env[f"DD_{dd}"] = str(travail / f"{dd}.dat")
    rc = subprocess.run([str(RACINE / "build/VIRBCL")], env=env, capture_output=True).returncode
    assert rc == 16
