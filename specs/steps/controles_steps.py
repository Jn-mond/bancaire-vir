"""Étapes Gherkin des contrôles de montant (RG-06), de BIC (RG-10) et de
jeu de caractères (RG-12) : elles appellent les modules COBOL."""

import re
import sys
from pathlib import Path

from behave import then, when

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests" / "python"))
from pilote import controler_bic, controler_montant, controler_texte  # noqa: E402


# --- RG-06 -----------------------------------------------------------------
@when('le virement porte un montant de "{montant}" centimes')
def etape_montant(context, montant):
    [context.resultat] = controler_montant([(montant, " ")])


@when('le virement porte un montant de "{montant}" centimes avec l\'indicateur "{indic}"')
def etape_montant_indic(context, montant, indic):
    [context.resultat] = controler_montant([(montant, " " if indic == "-" else indic)])


@then("le montant est accepté")
def etape_montant_accepte(context):
    assert context.resultat.valide, context.resultat


@then('le montant est refusé avec le code "{code}"')
def etape_montant_refuse(context, code):
    assert not context.resultat.valide, context.resultat
    assert context.resultat.code_iso == code, context.resultat


# --- RG-10 -----------------------------------------------------------------
@when('la banque du bénéficiaire est identifiée par le BIC "{bic}"')
def etape_bic(context, bic):
    [context.resultat] = controler_bic([bic])


@when("la remise ne fournit pas de BIC")
def etape_bic_absent(context):
    [context.resultat] = controler_bic([""])


@then("le BIC est accepté")
def etape_bic_accepte(context):
    assert context.resultat.valide, context.resultat


@then('le BIC est refusé avec le code "{code}"')
def etape_bic_refuse(context, code):
    assert not context.resultat.valide, context.resultat
    assert context.resultat.code_iso == code, context.resultat


# --- RG-12 -----------------------------------------------------------------
@when('le motif du virement est "{texte}"')
def etape_motif(context, texte):
    [context.resultat] = controler_texte([texte], identifiant=False)


@when("l'identifiant de bout en bout est \"{texte}\"")
def etape_identifiant(context, texte):
    [context.resultat] = controler_texte([texte], identifiant=True)


@then("le texte est {verdict}")
def etape_verdict(context, verdict):
    if verdict == "accepté":
        assert context.resultat.valide, context.resultat
        return
    m = re.fullmatch(r"refusé en position (\d+)", verdict)
    assert m, f"verdict inconnu : {verdict}"
    assert context.resultat.code_iso == "FF01", context.resultat
    assert context.resultat.position == int(m.group(1)), context.resultat
