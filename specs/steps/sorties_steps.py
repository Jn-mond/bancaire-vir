"""Étapes Gherkin des sorties ISO 20022 (lot 4) : elles relisent le pacs.008
et les pain.002 produits par l'étape STEP070 de la chaîne, après les avoir
validés contre les schémas de l'EPC. L'état et la chaîne sont montés par les
étapes du traitement de nuit (chaine_steps.py)."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from behave import then
from lxml import etree

RACINE = Path(__file__).resolve().parents[2]
P2 = {"p": "urn:iso:std:iso:20022:tech:xsd:pain.002.001.10"}
P8 = {"p": "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"}
XSD_PAIN002 = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC132-08_2025_V1.0_pain.002.001.10.xsd")))
XSD_PACS008 = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC115-06_2025_V1.0_pacs.008.001.08.xsd")))


def _pacs008(context):
    assert context.cr.pacs008 is not None, context.cr.journal
    document = etree.parse(str(context.cr.pacs008)).getroot()
    XSD_PACS008.assertValid(document)
    return document


def _compte_rendu(context, msg_id):
    for chemin in context.cr.pain002:
        document = etree.parse(str(chemin)).getroot()
        XSD_PAIN002.assertValid(document)
        if document.findtext("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts/p:OrgnlMsgId", namespaces=P2) == msg_id:
            return document
    raise AssertionError(f"pas de compte rendu pour {msg_id} : {context.cr.pain002}")


@then("le pacs.008 du jour porte {nb:d} virements pour {total} EUR réglés le {jour}")
@then("le pacs.008 du jour porte {nb:d} virement pour {total} EUR réglés le {jour}")
def etape_pacs008(context, nb, total, jour):
    entete = _pacs008(context).find("p:FIToFICstmrCdtTrf/p:GrpHdr", P8)
    assert entete.findtext("p:NbOfTxs", namespaces=P8) == str(nb)
    assert Decimal(entete.findtext("p:TtlIntrBkSttlmAmt", namespaces=P8)) == Decimal(total)
    attendu = datetime.strptime(jour, "%d/%m/%Y").date().isoformat()
    assert entete.findtext("p:IntrBkSttlmDt", namespaces=P8) == attendu


@then('la banque du bénéficiaire du virement "{e2e}" a le BIC "{bic}"')
def etape_bic(context, e2e, bic):
    for virement in _pacs008(context).findall("p:FIToFICstmrCdtTrf/p:CdtTrfTxInf", P8):
        if virement.findtext("p:PmtId/p:EndToEndId", namespaces=P8) == e2e:
            assert virement.findtext("p:CdtrAgt/p:FinInstnId/p:BICFI", namespaces=P8) == bic
            return
    raise AssertionError(f"{e2e} absent du pacs.008")


@then("aucun pacs.008 n'est produit")
def etape_sans_pacs008(context):
    assert context.cr.pacs008 is None


@then("aucun compte rendu pain.002 n'est produit")
def etape_sans_pain002(context):
    assert context.cr.pain002 == [], context.cr.pain002


@then('le compte rendu de la remise "{msg_id}" rejette le virement "{e2e}" avec le code "{code}"')
def etape_rejet_virement(context, msg_id, e2e, code):
    virements = [(v.findtext("p:OrgnlEndToEndId", namespaces=P2), v.findtext("p:TxSts", namespaces=P2),
                  v.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2))
                 for v in _compte_rendu(context, msg_id).iterfind(".//p:TxInfAndSts", P2)]
    assert virements == [(e2e, "RJCT", code)], virements


@then('le compte rendu de la remise "{msg_id}" rejette toute la remise avec le code "{code}"')
def etape_rejet_remise(context, msg_id, code):
    groupe = _compte_rendu(context, msg_id).find("p:CstmrPmtStsRpt/p:OrgnlGrpInfAndSts", P2)
    assert groupe.findtext("p:GrpSts", namespaces=P2) == "RJCT"
    assert groupe.findtext("p:StsRsnInf/p:Rsn/p:Cd", namespaces=P2) == code
