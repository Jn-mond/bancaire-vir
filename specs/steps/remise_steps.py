"""Étapes Gherkin de la réception d'une remise (RG-01, RG-03) : elles
construisent une remise pain.001.001.09 et appellent l'adaptateur d'entrée."""

import sys
from datetime import date
from pathlib import Path

from behave import given, then, when

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "python"))
from virsepa import generateur  # noqa: E402
from virsepa.generateur import Lot, Remise, Transaction  # noqa: E402
from virsepa.remise import convertir  # noqa: E402

XSD = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"
DONNEUR = "SAS MAISON VERDIER ET FILS"
LOTS = {
    "LOT-01": [("FAC-2026-0118", "1250.00", "DE89370400440532013000", "MULLER GMBH"),
               ("FAC-2026-0119", "89.90", "FR7630006000011234567890189", "SARL LES ATELIERS DU CANAL")],
    "LOT-02": [("SAL-2026-12-001", "2100.00", "FR7630004000031234567890143", "DURAND CLAIRE"),
               ("SAL-2026-12-002", "1985.37", "BE68539007547034", "PEETERS JAN")],
}


@given('une remise "{msg_id}" de la SAS MAISON VERDIER ET FILS')
def etape_remise(context, msg_id):
    context.remise = Remise(msg_id=msg_id, lots=[], initiateur=DONNEUR)
    context.xml = None


@given('un lot "{lot_id}" de {nb:d} virements pour {total} EUR')
def etape_lot(context, lot_id, nb, total):
    transactions = [Transaction(*valeurs) for valeurs in LOTS[lot_id]]
    assert len(transactions) == nb
    context.remise.lots.append(Lot(lot_id, date(2026, 12, 3), DONNEUR,
                                   "FR1420041010050500013M02606", transactions, bic_donneur="TRNVFRP0"))


def _lot(context, lot_id):
    return next(lot for lot in context.remise.lots if lot.pmtinf_id == lot_id)


@given('le premier virement du lot "{lot_id}" porte un montant de "{montant}"')
def etape_montant(context, lot_id, montant):
    _lot(context, lot_id).transactions[0].montant = montant


@given('le lot "{lot_id}" déclare {nb:d} virements')
def etape_nb_declare(context, lot_id, nb):
    _lot(context, lot_id).nb_tx_declare = nb


@given('le lot "{lot_id}" déclare un total de "{total}"')
def etape_total_lot(context, lot_id, total):
    _lot(context, lot_id).total_declare = total


@given('la remise déclare un total de "{total}"')
def etape_total_remise(context, total):
    context.remise.total_declare = total


@when("la banque reçoit la remise")
def etape_reception(context):
    context.resultat = convertir(generateur.vers_xml(context.remise), XSD)


@when("la banque reçoit un fichier qui n'est pas du XML bien formé")
def etape_reception_illisible(context):
    xml = generateur.vers_xml(context.remise)
    context.resultat = convertir(xml[: len(xml) // 2], XSD)


@then("{nb:d} virements sont transmis au moteur de contrôle")
def etape_transmis(context, nb):
    assert len(context.resultat.transactions) == nb, context.resultat


@then("aucun rejet n'est produit")
def etape_aucun_rejet(context):
    assert context.resultat.rejets == [], context.resultat.rejets


@then('toute la remise est rejetée avec le code "{code}" et la règle "{regle}"')
def etape_rejet_fichier(context, code, regle):
    assert context.resultat.transactions == []
    assert [(r.niveau, r.code, r.regle) for r in context.resultat.rejets] == [("F", code, regle)]


@then('le lot "{lot_id}" est rejeté avec le code "{code}"')
def etape_rejet_lot(context, lot_id, code):
    assert [(r.niveau, r.pmtinf_id, r.code) for r in context.resultat.rejets] == [("L", lot_id, code)]
