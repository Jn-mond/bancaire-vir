"""Lot 4 : sorties ISO 20022 de la chaîne (STEP070).

  RG-19  un compte rendu pain.002.001.10 par remise, et seulement pour les
         remises qui ont des rejets ce jour-là ;
  RG-18  un pacs.008.001.08 des virements émis, réglé à la date d'exécution
         retenue, qui est un jour ouvrable T2 et tient le délai D+1.

Les messages sont validés contre les schémas de l'EPC. Les tests reprennent
l'état initial et les remises du jeu d'essai commun (jeu_essai.py) (mercredi 2 décembre 2026).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from lxml import etree

from conftest import RACINE
from jeu_essai import BENEF_BE, DONNEUR, IBAN_DONNEUR, J, lancer, remise, tx
from virsepa import calendrier as cal
from virsepa import generateur, sorties
from virsepa.chaine import generation_courante
from virsepa.generateur import Lot, Remise

P2 = {"p": "urn:iso:std:iso:20022:tech:xsd:pain.002.001.10"}
P8 = {"p": "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"}
XSD_PAIN002 = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC132-08_2025_V1.0_pain.002.001.10.xsd")))
XSD_PACS008 = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC115-06_2025_V1.0_pacs.008.001.08.xsd")))


def pain002(cr) -> list[etree._Element]:
    documents = [etree.parse(str(chemin)).getroot() for chemin in cr.pain002]
    for document in documents:
        XSD_PAIN002.assertValid(document)
    return documents


def pacs008(cr) -> etree._Element:
    document = etree.parse(str(cr.pacs008)).getroot()
    XSD_PACS008.assertValid(document)
    return document


def textes(noeud, chemin, ns) -> list[str]:
    return [n.text for n in noeud.findall(chemin, ns)]


# --- RG-19 : pain.002 pour les seuls rejets -------------------------------------

@pytest.mark.regle("RG-19")
def test_aucun_compte_rendu_pour_une_remise_sans_rejet(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "1250.00")))
    assert cr.code_retour == 0 and cr.etapes["STEP070"] == 0
    assert cr.pain002 == []


@pytest.mark.regle("RG-19")
def test_virement_rejete_a_l_imputation(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "6000.00"), tx("E2E-0002", "6000.00")))
    [document] = pain002(cr)
    entete = document.find("p:CstmrPmtStsRpt/p:GrpHdr", P2)
    assert entete.findtext("p:MsgId", namespaces=P2) == "TRNV-STS-20261202-0002-0001"
    assert entete.findtext("p:DbtrAgt/p:FinInstnId/p:BICFI", namespaces=P2) == "TRNVFRP0"
    groupe = document.find("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts", P2)
    assert groupe.findtext("p:OrgnlMsgId", namespaces=P2) == "VIR-2026-12-02-0001"
    assert groupe.findtext("p:OrgnlMsgNmId", namespaces=P2) == "pain.001.001.09"
    assert groupe.find("p:GrpSts", P2) is None  # remise partiellement acceptée
    [lot] = document.findall("p:CstmrPmtStsRpt/p:OrgnlPmtInfAndSts", P2)
    assert lot.findtext("p:OrgnlPmtInfId", namespaces=P2) == "LOT-01"
    assert lot.find("p:PmtInfSts", P2) is None
    [virement] = lot.findall("p:TxInfAndSts", P2)
    assert virement.findtext("p:OrgnlEndToEndId", namespaces=P2) == "E2E-0002"
    assert virement.findtext("p:TxSts", namespaces=P2) == "RJCT"
    assert virement.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == "AM04"
    assert virement.findtext("p:StsRsnInf/p:Orgtr/p:Id/p:OrgId/p:AnyBIC", namespaces=P2) == "TRNVFRP0"


@pytest.mark.regle("RG-19")
def test_virements_rejetes_au_controle_regroupes_par_lot(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(
        tx("E2E-0001", "100.00", devise="USD"), tx("E2E-0002", "50.00"),
        tx("E2E-0003", "10.00", "FR1420041010050500013M02607")))
    [document] = pain002(cr)
    [lot] = document.findall("p:CstmrPmtStsRpt/p:OrgnlPmtInfAndSts", P2)
    assert textes(lot, "p:TxInfAndSts/p:OrgnlEndToEndId", P2) == ["E2E-0001", "E2E-0003"]
    assert textes(lot, "p:TxInfAndSts/p:StsRsnInf/p:Rsn/p:Cd", P2) == ["AM03", "AC01"]
    ids = textes(lot, "p:TxInfAndSts/p:StsId", P2)
    assert len(set(ids)) == 2


@pytest.mark.regle("RG-19", "RG-02")
def test_remise_en_double_rejetee_au_niveau_du_groupe(etat, tmp_path):
    xml = remise(tx("E2E-0001", "1250.00"), tx("E2E-0002", "89.90", BENEF_BE, "PEETERS JAN"))
    lancer(etat, tmp_path, xml)
    cr = lancer(etat, tmp_path, xml, jour=date(2026, 12, 3), nom="run2")
    [document] = pain002(cr)
    groupe = document.find("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts", P2)
    assert groupe.findtext("p:GrpSts", namespaces=P2) == "RJCT"
    assert groupe.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == "AM05"
    assert groupe.findtext("p:OrgnlNbOfTxs", namespaces=P2) == "2"
    assert Decimal(groupe.findtext("p:OrgnlCtrlSum", namespaces=P2)) == Decimal("1339.90")
    assert document.findall("p:CstmrPmtStsRpt/p:OrgnlPmtInfAndSts", P2) == []


@pytest.mark.regle("RG-19", "RG-03")
def test_lot_rejete_par_l_adaptateur(etat, tmp_path):
    lot = Lot("LOT-01", J, DONNEUR, IBAN_DONNEUR, [tx("E2E-0001", "100.00")],
              bic_donneur="TRNVFRP0", nb_tx_declare=2)
    cr = lancer(etat, tmp_path, generateur.vers_xml(Remise("VIR-2026-12-02-0001", [lot], DONNEUR)))
    [document] = pain002(cr)
    [lot] = document.findall("p:CstmrPmtStsRpt/p:OrgnlPmtInfAndSts", P2)
    assert lot.findtext("p:PmtInfSts", namespaces=P2) == "RJCT"
    assert lot.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == "AM20"
    assert lot.findtext("p:OrgnlNbOfTxs", namespaces=P2) == "1"
    assert lot.findall("p:TxInfAndSts", P2) == []


@pytest.mark.regle("RG-19", "RG-03")
@pytest.mark.parametrize("faux, code", [({"nb_tx_declare": 2}, "AM19"), ({"total_declare": "99.00"}, "AM16")])
def test_en_tete_faux_rendu_au_niveau_du_groupe(etat, tmp_path, faux, code):
    lot = Lot("LOT-01", J, DONNEUR, IBAN_DONNEUR, [tx("E2E-0001", "100.00")], bic_donneur="TRNVFRP0")
    cr = lancer(etat, tmp_path, generateur.vers_xml(Remise("VIR-2026-12-02-0001", [lot], DONNEUR, **faux)))
    assert cr.emis == []
    [document] = pain002(cr)
    groupe = document.find("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts", P2)
    assert groupe.findtext("p:GrpSts", namespaces=P2) == "RJCT"
    assert groupe.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == code
    assert document.findall("p:CstmrPmtStsRpt/p:OrgnlPmtInfAndSts", P2) == []


@pytest.mark.regle("RG-19", "RG-01")
def test_fichier_illisible_sans_identifiant(etat, tmp_path):
    cr = lancer(etat, tmp_path, b"pas du XML")
    [document] = pain002(cr)
    groupe = document.find("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts", P2)
    assert groupe.findtext("p:OrgnlMsgId", namespaces=P2) == "NOTPROVIDED"
    assert groupe.findtext("p:GrpSts", namespaces=P2) == "RJCT"
    assert groupe.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == "FF01"


@pytest.mark.regle("RG-19", "RG-15")
def test_rejet_differe_d_un_virement_entrepose(etat, tmp_path):
    """Remise du mercredi pour le samedi ; une autre remise vide le compte
    jeudi ; le lundi, le virement entreposé est rejeté et son compte rendu
    part ce jour-là, en même temps que celui de la remise du lundi."""
    lancer(etat, tmp_path, remise(tx("E2E-SAM", "9000.00"), date_execution=date(2026, 12, 5)))
    jeudi = date(2026, 12, 3)
    cr = lancer(etat, tmp_path, remise(tx("E2E-JEU", "5000.00"), msg_id="VIR-2026-12-03-0001",
                                       date_execution=jeudi), jour=jeudi, nom="run2")
    assert cr.pain002 == []
    lundi = date(2026, 12, 7)
    cr = lancer(etat, tmp_path, remise(tx("E2E-LUN", "10.00", devise="USD"), msg_id="VIR-2026-12-07-0001",
                                       date_execution=lundi), jour=lundi, nom="run3")
    documents = pain002(cr)
    origines = [d.findtext("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts/p:OrgnlMsgId", namespaces=P2)
                for d in documents]
    assert origines == ["VIR-2026-12-02-0001", "VIR-2026-12-07-0001"]
    assert [d.findtext("p:CstmrPmtStsRpt/p:GrpHdr/p:MsgId", namespaces=P2) for d in documents] == [
        "TRNV-STS-20261207-0004-0001", "TRNV-STS-20261207-0004-0002"]
    assert textes(documents[0], ".//p:TxInfAndSts/p:StsRsnInf/p:Rsn/p:Cd", P2) == ["AM04"]


@pytest.mark.regle("RG-19", "RG-22")
def test_rejet_rg22_rendu_au_client(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", "NL91ABNA0417164300", "VAN DIJK HANDEL BV"),
                                       tx("E2E-0002", "50.00")))
    assert len(cr.emis) == 1
    [document] = pain002(cr)
    assert textes(document, ".//p:TxInfAndSts/p:StsRsnInf/p:Rsn/p:Cd", P2) == ["RC04"]


# --- RG-18 : pacs.008, date de règlement et délai d'exécution --------------------

@pytest.mark.regle("RG-18")
def test_virements_emis_vers_la_place(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "1250.00", motif="FACTURE 2026-118"),
                                       tx("E2E-0002", "89.90", BENEF_BE, "PEETERS JAN", bic="DEMFBEB0XXX")))
    document = pacs008(cr)
    entete = document.find("p:FIToFICstmrCdtTrf/p:GrpHdr", P8)
    assert entete.findtext("p:MsgId", namespaces=P8) == "TRNV-SCT-20261202-0002"
    assert entete.findtext("p:NbOfTxs", namespaces=P8) == "2"
    assert entete.find("p:TtlIntrBkSttlmAmt", P8).text == "1339.90"
    assert entete.find("p:TtlIntrBkSttlmAmt", P8).get("Ccy") == "EUR"
    assert entete.findtext("p:IntrBkSttlmDt", namespaces=P8) == "2026-12-02"
    assert entete.findtext("p:SttlmInf/p:SttlmMtd", namespaces=P8) == "CLRG"
    assert entete.findtext("p:PmtTpInf/p:SvcLvl/p:Cd", namespaces=P8) == "SEPA"
    v1, v2 = document.findall("p:FIToFICstmrCdtTrf/p:CdtTrfTxInf", P8)
    assert v1.findtext("p:PmtId/p:EndToEndId", namespaces=P8) == "E2E-0001"
    assert len({v.findtext("p:PmtId/p:TxId", namespaces=P8) for v in (v1, v2)}) == 2
    assert v1.find("p:IntrBkSttlmAmt", P8).text == "1250.00"
    assert v1.findtext("p:ChrgBr", namespaces=P8) == "SLEV"
    assert v1.findtext("p:Dbtr/p:Nm", namespaces=P8) == "SAS MAISON VERDIER ET FILS"
    assert v1.findtext("p:DbtrAcct/p:Id/p:IBAN", namespaces=P8) == IBAN_DONNEUR
    assert v1.findtext("p:DbtrAgt/p:FinInstnId/p:BICFI", namespaces=P8) == "TRNVFRP0"
    # BIC déduit de l'IBAN par l'annuaire (RG-22), ou fourni par le client.
    assert v1.findtext("p:CdtrAgt/p:FinInstnId/p:BICFI", namespaces=P8) == "DEMCDEF0"
    assert v2.findtext("p:CdtrAgt/p:FinInstnId/p:BICFI", namespaces=P8) == "DEMFBEB0XXX"
    assert v1.findtext("p:Cdtr/p:Nm", namespaces=P8) == "MULLER GMBH"
    assert v1.findtext("p:CdtrAcct/p:Id/p:IBAN", namespaces=P8) == "DE89370400440532013000"
    assert v1.findtext("p:RmtInf/p:Ustrd", namespaces=P8) == "FACTURE 2026-118"
    assert v2.find("p:RmtInf", P8) is None


@pytest.mark.regle("RG-18")
def test_aucun_pacs008_sans_virement_emis(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 12, 5)))
    assert cr.emis == [] and cr.pacs008 is None


@pytest.mark.regle("RG-18", "RG-16")
def test_virement_entrepose_regle_le_jour_ouvrable_suivant(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 12, 5)))
    cr = lancer(etat, tmp_path, None, jour=date(2026, 12, 7), nom="run2")
    document = pacs008(cr)
    assert document.findtext("p:FIToFICstmrCdtTrf/p:GrpHdr/p:IntrBkSttlmDt", namespaces=P8) == "2026-12-07"


@pytest.mark.regle("RG-18", "RG-16")
def test_date_demandee_passee_reglee_le_jour_de_traitement(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), date_execution=date(2026, 11, 20)))
    document = pacs008(cr)
    assert document.findtext("p:FIToFICstmrCdtTrf/p:GrpHdr/p:IntrBkSttlmDt", namespaces=P8) == "2026-12-02"


@pytest.mark.regle("RG-18", "RG-21")
def test_relance_de_l_emission_seule_donne_les_memes_messages(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "6000.00"), tx("E2E-0002", "6000.00")))
    generation = etat / generation_courante(etat)
    relance = sorties.emettre(generation, J, tmp_path / "relance")
    assert relance.code_retour == 0
    assert relance.pacs008.read_bytes() == cr.pacs008.read_bytes()
    assert [p.read_bytes() for p in relance.pain002] == [p.read_bytes() for p in cr.pain002]


# --- RG-18 : règle de date, vérifiée seule ------------------------------------------

def trn(origine: str, demandee: date, retenue: date) -> dict:
    return {"TRN-ORIGINE": origine, "TRN-REQ-DATE": int(f"{demandee:%Y%m%d}"),
            "TRN-DATE-EXEC": int(f"{retenue:%Y%m%d}"), "TRN-E2E-ID": "E2E-TEST"}


def premier_ouvrable(jour: date) -> date:
    while not cal.est_ouvrable(jour):
        jour += timedelta(days=1)
    return jour


@pytest.mark.regle("RG-18")
@pytest.mark.parametrize("virement, jour", [
    (trn("R", J, J - timedelta(days=1)), J),                          # retenue autre que le jour
    (trn("R", J + timedelta(days=1), J), J),                          # réglé avant la date demandée
    (trn("R", date(2026, 12, 5), date(2026, 12, 5)), date(2026, 12, 5)),  # samedi : T2 fermé
])
def test_date_de_reglement_refusee(virement, jour):
    with pytest.raises(sorties.ErreurEmission):
        sorties.date_reglement(virement, jour)


@pytest.mark.regle("RG-18")
@settings(max_examples=200, deadline=None)
@given(st.dates(min_value=date(2026, 1, 1), max_value=date(2028, 12, 31)))
def test_entrepose_regle_au_premier_jour_ouvrable_sinon_retard_signale(demandee):
    """Pour un virement entreposé, le moment de réception est la date demandée
    (directive (UE) 2015/2366, art. 78) : il est réglé le premier jour ouvrable
    T2 à partir de cette date ; un jour plus tard, le retard est signalé."""
    reglement = premier_ouvrable(demandee)
    assert sorties.date_reglement(trn("E", demandee, reglement), reglement) == reglement
    assert sorties.retard(trn("E", demandee, reglement)) is None
    suivant = premier_ouvrable(reglement + timedelta(days=1))
    assert "RETARD" in sorties.retard(trn("E", demandee, suivant))


@pytest.mark.regle("RG-18")
@settings(max_examples=200, deadline=None)
@given(st.dates(min_value=date(2026, 1, 1), max_value=date(2028, 12, 31)), st.integers(0, 60))
def test_remise_du_jour_reglee_le_jour_de_reception(jour, avance):
    """Virement de la remise du jour : réglé le jour même (D+0), si c'est un
    jour ouvrable et que la date demandée est échue."""
    jour = premier_ouvrable(jour)
    demandee = jour - timedelta(days=avance)
    assert sorties.date_reglement(trn("R", demandee, jour), jour) == jour
