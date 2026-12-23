"""Adaptateur d'entrée : pain.001.001.09 -> enregistrements VIRTRN.

RG-01 : remise conforme au schéma XSD de l'EPC, sinon rejet du fichier (FF01).
RG-03 : nombre et total déclarés égaux au contenu, sinon rejet du lot
        (ou du fichier pour l'en-tête de groupe) avec AM20 ou AM17 (AM19 ou AM16).
Le reste de la conversion est vérifié champ par champ.
"""

from __future__ import annotations

import subprocess
import sys
from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from conftest import RACINE
from virsepa import enregistrements as e
from virsepa import generateur
from virsepa.generateur import Adresse, Lot, Remise, Transaction
from virsepa.remise import _montant, convertir

XSD = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"


def remise_type(**surcharges) -> Remise:
    """Une remise de deux lots, deux transactions chacun, donnée en clair."""
    lot1 = Lot(
        pmtinf_id="LOT-2026-12-02-01",
        date_execution=date(2026, 12, 3),
        nom_donneur="SAS MAISON VERDIER ET FILS",
        iban_donneur="FR1420041010050500013M02606",
        bic_donneur="TRNVFRP0",
        adresse_donneur=Adresse("S", rue="12 RUE DES TANNEURS", cp="93420", ville="VILLEPINTE", pays="FR"),
        transactions=[
            Transaction("FAC-2026-0118", "1250.00", "DE89370400440532013000", "MULLER GMBH",
                        bic="COBADEFFXXX", motif="FACTURE 2026-118"),
            Transaction("FAC-2026-0119", "89.90", "FR7630006000011234567890189", "SARL LES ATELIERS DU CANAL",
                        adresse=Adresse("H", ville="LYON", pays="FR", lignes=["4 QUAI DU COMMERCE"])),
        ],
    )
    lot2 = Lot(
        pmtinf_id="LOT-2026-12-02-02",
        date_execution=date(2026, 12, 4),
        nom_donneur="SAS MAISON VERDIER ET FILS",
        iban_donneur="FR1420041010050500013M02606",
        bic_donneur="TRNVFRP0",
        transactions=[
            Transaction("SAL-2026-12-001", "2100.00", "FR7630004000031234567890143", "DURAND CLAIRE",
                        adresse=Adresse("U", pays="FR", lignes=["8 ALLEE DES PINS", "77500 CHELLES"])),
            Transaction("SAL-2026-12-002", "1985.37", "BE68539007547034", "PEETERS JAN"),
        ],
    )
    valeurs = dict(msg_id="VIR-2026-12-02-0001", lots=[lot1, lot2],
                   initiateur="SAS MAISON VERDIER ET FILS")
    valeurs.update(surcharges)
    return Remise(**valeurs)


def convertir_remise(remise: Remise):
    return convertir(generateur.vers_xml(remise), XSD)


# --- RG-01 -----------------------------------------------------------------

@pytest.mark.regle("RG-01")
def test_remise_conforme_convertie_sans_rejet():
    resultat = convertir_remise(remise_type())
    assert resultat.rejets == []
    assert len(resultat.transactions) == 4
    assert resultat.code_retour == 0


@pytest.mark.regle("RG-01")
def test_xml_mal_forme_rejet_du_fichier():
    resultat = convertir(b"<Document><CstmrCdtTrfInitn><GrpHdr><MsgId>VIR-X</MsgId>", XSD)
    assert resultat.transactions == []
    [rejet] = resultat.rejets
    assert (rejet.niveau, rejet.code, rejet.regle) == ("F", "FF01", "RG-01")
    assert rejet.msg_id == "VIR-X"
    assert resultat.code_retour == 4


@pytest.mark.regle("RG-01")
def test_remise_non_conforme_au_schema_rejet_du_fichier():
    xml = generateur.vers_xml(remise_type()).replace(b"<EndToEndId>FAC-2026-0119</EndToEndId>", b"")
    resultat = convertir(xml, XSD)
    assert resultat.transactions == []
    [rejet] = resultat.rejets
    assert (rejet.niveau, rejet.code, rejet.regle) == ("F", "FF01", "RG-01")
    assert rejet.msg_id == "VIR-2026-12-02-0001"


@pytest.mark.regle("RG-01")
def test_chargebearer_autre_que_slev_refuse_par_le_schema_epc():
    remise = remise_type()
    remise.lots[0].chrg_br = "SHAR"
    [rejet] = convertir_remise(remise).rejets
    assert (rejet.niveau, rejet.code) == ("F", "FF01")


# --- RG-03 -----------------------------------------------------------------

@pytest.mark.regle("RG-03")
def test_nombre_declare_faux_rejet_du_seul_lot():
    remise = remise_type()
    remise.lots[1].nb_tx_declare = 3
    resultat = convertir_remise(remise)
    [rejet] = resultat.rejets
    assert (rejet.niveau, rejet.code, rejet.regle) == ("L", "AM20", "RG-03")
    assert rejet.pmtinf_id == "LOT-2026-12-02-02"
    assert rejet.nb_tx == 2 and rejet.montant == Decimal("4085.37")
    assert [t["TRN-PMTINF-ID"] for t in resultat.transactions] == ["LOT-2026-12-02-01"] * 2
    assert resultat.code_retour == 4


@pytest.mark.regle("RG-03")
def test_total_declare_faux_rejet_du_lot():
    remise = remise_type()
    remise.lots[0].total_declare = "1339.91"
    [rejet] = convertir_remise(remise).rejets
    assert (rejet.niveau, rejet.code, rejet.pmtinf_id) == ("L", "AM17", "LOT-2026-12-02-01")


@pytest.mark.regle("RG-03")
def test_en_tete_de_groupe_faux_rejet_du_fichier():
    resultat = convertir_remise(remise_type(nb_tx_declare=5))
    [rejet] = resultat.rejets
    assert (rejet.niveau, rejet.code) == ("F", "AM19")
    assert resultat.transactions == []
    resultat = convertir_remise(remise_type(total_declare="5000.00"))
    assert [(r.niveau, r.code) for r in resultat.rejets] == [("F", "AM16")]


@pytest.mark.regle("RG-03")
def test_le_total_est_compare_en_valeur_decimale():
    remise = remise_type()
    remise.lots[0].total_declare = "1339.9"
    remise.total_declare = "5425.27"
    resultat = convertir_remise(remise)
    assert resultat.rejets == []
    assert len(resultat.transactions) == 4


# --- Règles assurées par le schéma de l'EPC (rejet du fichier) ----------------

@pytest.mark.regle("RG-01", "RG-04", "RG-06", "RG-10", "RG-11", "RG-13")
@pytest.mark.parametrize(
    "regle, alteration",
    [
        ("RG-04", lambda r: setattr(r.lots[0].transactions[0], "svc_lvl", "NURG")),
        ("RG-06", lambda r: setattr(r.lots[0].transactions[0], "montant", "0.00")),
        ("RG-06", lambda r: setattr(r.lots[0].transactions[0], "montant", "1000000000.00")),
        ("RG-06", lambda r: setattr(r.lots[0].transactions[0], "montant", "1250.001")),
        ("RG-10", lambda r: setattr(r.lots[0].transactions[0], "bic", "COBADEFF12")),
        ("RG-11", lambda r: setattr(r.lots[0].transactions[0], "nom", "X" * 71)),
        ("RG-13", lambda r: setattr(r.lots[0].transactions[0], "e2e", "E" * 36)),
    ],
)
def test_regle_portee_par_le_schema_epc_rejette_le_fichier(regle, alteration):
    remise = remise_type()
    alteration(remise)
    resultat = convertir_remise(remise)
    assert resultat.transactions == []
    assert [(r.niveau, r.code, r.regle) for r in resultat.rejets] == [("F", "FF01", "RG-01")]


@pytest.mark.regle("RG-05")
def test_devise_non_controlee_par_le_schema_transmise_au_moteur():
    remise = remise_type()
    remise.lots[0].transactions[0].devise = "USD"
    remise.lots[0].transactions[0].montant = "1250.00"
    resultat = convertir_remise(remise)
    assert resultat.rejets == []
    assert resultat.transactions[0]["TRN-CCY"] == "USD"


# --- RG-22 : BIC du bénéficiaire déductible de l'IBAN ---------------------------

@pytest.mark.regle("RG-22")
def test_iban_seul_d_une_banque_inconnue_rejete_avant_le_moteur():
    remise = remise_type()
    remise.lots[0].transactions[1].iban = "NL91ABNA0417164300"
    resultat = convertir_remise(remise)
    [rejet] = resultat.rejets
    assert (rejet.niveau, rejet.code, rejet.regle) == ("T", "RC04", "RG-22")
    assert (rejet.pmtinf_id, rejet.seq, rejet.e2e) == ("LOT-2026-12-02-01", 2, "FAC-2026-0119")
    assert (rejet.montant, rejet.nb_tx) == (Decimal("89.90"), 1)
    assert [t["TRN-SEQ"] for t in resultat.transactions] == [1, 3, 4]
    assert resultat.code_retour == 4


@pytest.mark.regle("RG-22")
def test_bic_fourni_par_le_client_dispense_de_l_annuaire():
    remise = remise_type()
    remise.lots[0].transactions[1].iban = "NL91ABNA0417164300"
    remise.lots[0].transactions[1].bic = "ABNANL2A"
    resultat = convertir_remise(remise)
    assert resultat.rejets == [] and len(resultat.transactions) == 4


@pytest.mark.regle("RG-22")
def test_iban_mal_forme_laisse_au_controle_rg07():
    """Un IBAN à clé fausse n'est pas jugé ici : PGVIRCTL le rejettera AC01."""
    remise = remise_type()
    remise.lots[0].transactions[1].iban = "FR1420041010050500013M02607"
    resultat = convertir_remise(remise)
    assert resultat.rejets == [] and len(resultat.transactions) == 4


# --- Conversion champ par champ ----------------------------------------------

@pytest.mark.technique("conversion de la remise, toutes zones")
def test_conversion_champ_par_champ():
    [t1, t2, t3, t4] = convertir_remise(remise_type()).transactions
    assert t1["TRN-MSG-ID"] == "VIR-2026-12-02-0001"
    assert t1["TRN-PMTINF-ID"] == "LOT-2026-12-02-01"
    assert [t["TRN-SEQ"] for t in (t1, t2, t3, t4)] == [1, 2, 3, 4]
    assert (t1["TRN-PMT-MTD"], t1["TRN-SVC-LVL"], t1["TRN-CHRG-BR"]) == ("TRF", "SEPA", "SLEV")
    assert t1["TRN-REQ-DATE"] == 20261203 and t3["TRN-REQ-DATE"] == 20261204
    assert t1["TRN-DBTR-NAME"] == "SAS MAISON VERDIER ET FILS"
    assert (t1["TRN-DBTR-ADR-TYP"], t1["TRN-DBTR-TOWN"], t1["TRN-DBTR-CTRY"]) == ("S", "VILLEPINTE", "FR")
    assert t3["TRN-DBTR-ADR-TYP"] == " "
    assert t1["TRN-DBTR-IBAN"] == "FR1420041010050500013M02606"
    assert t1["TRN-DBTR-BIC"] == "TRNVFRP0"
    assert t1["TRN-E2E-ID"] == "FAC-2026-0118"
    assert (t1["TRN-CCY"], t1["TRN-AMOUNT"], t1["TRN-AMT-FLAG"]) == ("EUR", Decimal("1250.00"), " ")
    assert t1["TRN-CDTR-BIC"] == "COBADEFFXXX" and t2["TRN-CDTR-BIC"] == ""
    assert t1["TRN-CDTR-NAME"] == "MULLER GMBH"
    assert (t1["TRN-CDTR-ADR-TYP"], t2["TRN-CDTR-ADR-TYP"], t3["TRN-CDTR-ADR-TYP"]) == (" ", "H", "U")
    assert (t2["TRN-CDTR-TOWN"], t2["TRN-CDTR-CTRY"]) == ("LYON", "FR")
    assert t1["TRN-CDTR-IBAN"] == "DE89370400440532013000"
    assert (t1["TRN-RMT-USTRD"], t1["TRN-RMT-COUNT"]) == ("FACTURE 2026-118", 1)
    assert (t2["TRN-RMT-USTRD"], t2["TRN-RMT-COUNT"]) == ("", 0)
    assert t1["TRN-NOM-FLAG"] == " "


@pytest.mark.regle("RG-04")
def test_service_porte_au_niveau_transaction_repris():
    remise = remise_type()
    remise.lots[0].svc_lvl = None
    remise.lots[0].transactions[0].svc_lvl = "SEPA"
    t1, t2 = convertir_remise(remise).transactions[:2]
    assert (t1["TRN-SVC-LVL"], t2["TRN-SVC-LVL"]) == ("SEPA", "")


@pytest.mark.regle("RG-06")
@pytest.mark.parametrize(
    "montant, attendu, indic",
    [("1250.5", Decimal("1250.5"), " "), ("0.01", Decimal("0.01"), " "),
     ("999999999.99", Decimal("999999999.99"), " "), ("0.001", Decimal("0"), "D"),
     ("1250.000", Decimal("0"), "D"), ("1000000000.00", Decimal("0"), "O")],
)
def test_indicateur_de_montant_pour_un_schema_moins_strict(montant, attendu, indic):
    """Avec le schéma EPC, ces montants n'arrivent jamais jusqu'ici. L'indicateur
    sert si l'adaptateur valide un jour contre le schéma ISO, plus permissif."""
    assert _montant(montant) == (attendu, indic)


@pytest.mark.regle("RG-06")
def test_montant_avec_une_decimale_porte_au_centime():
    remise = remise_type()
    remise.lots[0].transactions[0].montant = "1250.5"
    t1 = convertir_remise(remise).transactions[0]
    assert (t1["TRN-AMOUNT"], t1["TRN-AMT-FLAG"]) == (Decimal("1250.50"), " ")


@pytest.mark.technique("conversion de la remise, toutes zones")
@settings(max_examples=60, deadline=None)
@given(st.integers(min_value=0, max_value=10_000), st.integers(1, 4), st.integers(1, 6))
def test_aller_retour_remise_generee(graine, nb_lots, nb_tx):
    remise = generateur.generer(nb_lots, nb_tx, graine)
    resultat = convertir_remise(remise)
    assert resultat.rejets == []
    sources = [(lot, tx) for lot in remise.lots for tx in lot.transactions]
    assert len(resultat.transactions) == len(sources)
    for (lot, tx), t in zip(sources, resultat.transactions, strict=True):
        assert t["TRN-PMTINF-ID"] == lot.pmtinf_id
        assert t["TRN-DBTR-IBAN"] == lot.iban_donneur
        assert t["TRN-E2E-ID"] == tx.e2e
        assert t["TRN-CDTR-IBAN"] == tx.iban
        assert t["TRN-CDTR-NAME"] == tx.nom[:70]
        assert t["TRN-AMOUNT"] == Decimal(tx.montant)
        assert t["TRN-RMT-USTRD"] == (tx.motif or "")


# --- Commande en ligne et lecture par le COBOL --------------------------------

@pytest.mark.technique("ligne de commande et codes retour de l'adaptateur")
def test_commande_ecrit_les_fichiers_et_rend_le_code_retour(tmp_path):
    entree = tmp_path / "remise.xml"
    entree.write_bytes(generateur.vers_xml(remise_type()))
    commande = [sys.executable, "-m", "virsepa.remise", "--xsd", str(XSD), str(entree),
                str(tmp_path / "VIRTRN.dat"), str(tmp_path / "VIRREJ.dat"),
                str(tmp_path / "VIRRCU.dat")]
    env = {"PYTHONPATH": str(RACINE / "src" / "python")}
    assert subprocess.run(commande, env=env).returncode == 0
    assert (tmp_path / "VIRTRN.dat").stat().st_size == 4 * 2000
    assert (tmp_path / "VIRREJ.dat").stat().st_size == 0
    assert (tmp_path / "VIRRCU.dat").stat().st_size == 100
    entree.write_bytes(b"pas du XML")
    assert subprocess.run(commande, env=env).returncode == 4
    assert (tmp_path / "VIRREJ.dat").stat().st_size == 200
    assert (tmp_path / "VIRRCU.dat").stat().st_size == 0
    commande[5] = str(tmp_path / "absent.xml")
    assert subprocess.run(commande, env=env, capture_output=True).returncode == 12


@pytest.mark.technique("format de VIRTRN relu par le COBOL")
def test_le_cobol_relit_le_fichier_produit(tmp_path):
    """Le copybook VIRTRN, compilé, retrouve chaque zone écrite par Python."""
    resultat = convertir_remise(remise_type())
    fichier = tmp_path / "VIRTRN.dat"
    fichier.write_bytes(b"".join(e.ecrire(e.VIRTRN, t) for t in resultat.transactions))
    env = {"COB_LIBRARY_PATH": str(RACINE / "build"), "DD_VIRTRN": str(fichier)}
    sortie = subprocess.run([str(RACINE / "build/PGVIRLEC")], env=env, capture_output=True,
                            text=True, check=True).stdout.splitlines()
    assert len(sortie) == 4
    for ligne, t in zip(sortie, resultat.transactions, strict=True):
        seq, e2e, montant, iban, ville, ligne2 = ligne.split(";")
        assert int(seq) == t["TRN-SEQ"]
        assert e2e.rstrip() == t["TRN-E2E-ID"]
        assert Decimal(montant) / 100 == t["TRN-AMOUNT"]
        assert iban.rstrip() == t["TRN-CDTR-IBAN"]
        assert ville.rstrip() == t["TRN-CDTR-TOWN"]
        assert ligne2.rstrip() == t["TRN-CDTR-ADR-LINE-2"]
    assert any(t["TRN-CDTR-ADR-LINE-2"] for t in resultat.transactions)
