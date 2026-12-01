"""Étapes Gherkin du contrôle IBAN : elles appellent le module COBOL VIRIBAN."""

import sys
from pathlib import Path

from behave import then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "python"))
from pilote_viriban import controler  # noqa: E402


@when("le virement est destiné à l'IBAN \"{iban}\"")
@when("le virement est émis depuis l'IBAN \"{iban}\"")
def etape_controle(context, iban):
    [context.resultat] = controler([iban])


@when("le virement est destiné à l'IBAN \"\"")
def etape_controle_vide(context):
    [context.resultat] = controler([""])


@then("l'IBAN est accepté")
def etape_accepte(context):
    assert context.resultat.valide, context.resultat


@then("l'IBAN est refusé avec le code \"{code}\"")
def etape_refuse(context, code):
    assert not context.resultat.valide, context.resultat
    assert context.resultat.code_iso == code, context.resultat


@then("le motif interne est \"{motif}\"")
def etape_motif(context, motif):
    assert context.resultat.rc == int(motif), context.resultat
