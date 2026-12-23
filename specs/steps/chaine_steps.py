"""Étapes Gherkin du traitement de nuit (lot 3) : elles montent un état
initial (comptes, calendrier T2, paramètres), déposent une remise et lancent
la chaîne complète PGVIRADE -> PGVIRCTL -> PGVIRIMP -> PGVIRBCL."""

import shutil
import sys
import tempfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from behave import given, then, when

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "python"))
from virsepa import enregistrements as e  # noqa: E402
from virsepa import generateur  # noqa: E402
from virsepa.chaine import executer, generation_courante, initialiser, lire  # noqa: E402
from virsepa.generateur import Lot, Remise, Transaction  # noqa: E402

XSD = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"


def _date(texte: str) -> date:
    return datetime.strptime(texte, "%d/%m/%Y").date()


def _lancer(context, **options):
    context.numero += 1
    context.cr = executer(context.etat, context.jour, context.xml,
                          context.dossier / f"run{context.numero}", XSD, **options)


def _construire(context):
    """Construit la remise au dernier moment : une étape peut encore changer
    la date d'exécution demandée."""
    msg_id, compte, transactions = context.remise
    titulaire = context.titulaires[compte]
    lot = Lot("LOT-01", context.date_execution or context.jour, titulaire, compte,
              transactions, bic_donneur="TRNVFRP0")
    context.xml = generateur.vers_xml(Remise(msg_id, [lot], titulaire))


@given("les comptes suivants tenus par la banque :")
def etape_comptes(context):
    context.dossier = Path(tempfile.mkdtemp(prefix="virsepa-"))
    context.add_cleanup(shutil.rmtree, context.dossier, ignore_errors=True)
    context.etat = context.dossier / "etat"
    context.numero = 0
    context.titulaires = {ligne["iban"]: ligne["titulaire"] for ligne in context.table}
    comptes = sorted(
        ({"CPT-IBAN": ligne["iban"], "CPT-STATUT": ligne["statut"],
          "CPT-SOLDE": Decimal(ligne["solde"]), "CPT-DECOUVERT": Decimal("0"),
          "CPT-TITULAIRE": ligne["titulaire"]} for ligne in context.table),
        key=lambda c: c["CPT-IBAN"])
    initialiser(context.etat, comptes=comptes,
                parametres={"PRM-FIN-ADR-NS": 0, "PRM-DUREE-MSG": 30,
                            "PRM-DUREE-DOUBLON": 30, "PRM-HORIZON": 365},
                calendrier=(date(2026, 11, 1), date(2028, 12, 31)))


@given("le traitement de nuit du {jour}")
def etape_jour(context, jour):
    context.jour = _date(jour)
    context.date_execution = None


@given('la remise "{msg_id}" du compte "{compte}" :')
def etape_remise(context, msg_id, compte):
    transactions = [Transaction(ligne["e2e"], ligne["montant"], ligne["iban"], "MULLER GMBH",
                                devise=ligne["devise"]) for ligne in context.table]
    context.remise = (msg_id, compte, transactions)
    context.date_execution = None


@given("une date d'exécution demandée au {jour}")
def etape_date_execution(context, jour):
    context.date_execution = _date(jour)


@given("la chaîne de nuit s'est exécutée")
def etape_deja_executee(context):
    _construire(context)
    _lancer(context)
    assert context.cr.code_retour in (0, 4), context.cr


@given('la chaîne de nuit s\'est arrêtée avant l\'étape "{etape}"')
def etape_incident(context, etape):
    _construire(context)
    _lancer(context, arret_avant=etape)
    assert context.cr.generation is None


@when("la chaîne de nuit s'exécute")
def etape_execution(context):
    _construire(context)
    _lancer(context)


@when("la chaîne de nuit est relancée")
def etape_relance(context):
    _lancer(context)


@when("la même remise est traitée à nouveau")
def etape_meme_remise(context):
    _lancer(context)


@when("le traitement de nuit du {jour} s'exécute sans nouvelle remise")
def etape_sans_remise(context, jour):
    context.jour = _date(jour)
    context.xml = None
    _lancer(context)


@then("{nb:d} virements sont émis")
@then("{nb:d} virement est émis")
def etape_emis(context, nb):
    assert len(context.cr.emis) == nb, context.cr.journal


@then('le solde du compte "{compte}" est de {montant} EUR')
def etape_solde(context, compte, montant):
    comptes = lire(context.etat / generation_courante(context.etat) / "VIRCPT.dat", e.VIRCPT)
    solde = next(c["CPT-SOLDE"] for c in comptes if c["CPT-IBAN"] == compte)
    assert solde == Decimal(montant), solde


@then("le bouclage de la chaîne est juste")
def etape_bouclage(context):
    assert context.cr.etapes["STEP050"] == 0, context.cr.journal
    assert "PGVIRBCL;BOUCLAGE;OK" in context.cr.journal


@then('le virement "{e2e}" est rejeté avec le code "{code}" et la règle "{regle}"')
def etape_rejet_virement(context, e2e, code, regle):
    rejets = [(r["REJ-NIVEAU"], r["REJ-E2E-ID"], r["REJ-CODE-ISO"], r["REJ-REGLE"])
              for r in context.cr.rejets]
    assert rejets == [("T", e2e, code, regle)], rejets


@then('toute la remise est rejetée par la chaîne avec le code "{code}" et la règle "{regle}"')
def etape_rejet_remise(context, code, regle):
    rejets = [(r["REJ-NIVEAU"], r["REJ-CODE-ISO"], r["REJ-REGLE"]) for r in context.cr.rejets]
    assert rejets == [("F", code, regle)], rejets
    assert context.cr.emis == []


@then("le virement \"{e2e}\" est entreposé jusqu'au {jour}")
def etape_entrepose(context, e2e, jour):
    attendu = int(_date(jour).strftime("%Y%m%d"))
    assert [(t["TRN-E2E-ID"], t["TRN-DATE-EXEC"]) for t in context.cr.entreposes] == [(e2e, attendu)]
