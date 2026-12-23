"""RG-06, RG-10, RG-12, RG-16 : tests de propriétés de SPVIRMNT, SPVIRBIC, SPVIRCAR, SPVIRDAT.

Chaque propriété compare le module COBOL à une référence Python écrite
directement à partir du texte officiel (expression régulière ou borne),
sur des données générées par Hypothesis.
"""

from __future__ import annotations

import re
import string
from datetime import datetime

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from pilote import controler_bic, controler_date, controler_montant, controler_texte

# EPC132-08 C2PSP IG 2025, section 1.4 : jeu de caractères latin.
JEU_EPC = string.ascii_letters + string.digits + "/-?:().,'+ "
# Caractères ASCII imprimables hors du jeu, pour provoquer des rejets.
HORS_JEU = "&@_#*!\"%$;<>=[]{}|~`^\\"
# Motif ISO 20022 BICFIDec2014Identifier (ISO 9362:2014).
MOTIF_BIC = re.compile(r"[A-Z0-9]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?")


def reference_texte(texte: str, identifiant: bool) -> tuple[int, int]:
    """Compte rendu attendu (RC, position) d'après la section 1.4."""
    contenu = texte.rstrip(" ")
    for position, car in enumerate(contenu, start=1):
        if car not in JEU_EPC:
            return 21, position
    if identifiant and contenu:
        if contenu.startswith("/"):
            return 22, 1
        if contenu.endswith("/"):
            return 22, len(contenu)
        if "//" in contenu:
            return 23, contenu.index("//") + 1
    return 0, 0


@pytest.mark.regle("RG-12")
@settings(max_examples=300, deadline=None)
@given(
    st.lists(st.text(JEU_EPC + HORS_JEU, max_size=140), min_size=1, max_size=20),
    st.booleans(),
)
def test_jeu_de_caracteres_conforme_a_la_reference(textes, identifiant):
    for texte, resultat in zip(textes, controler_texte(textes, identifiant), strict=True):
        attendu = reference_texte(texte, identifiant)
        assert (resultat.rc, resultat.position) == attendu, texte
        assert resultat.code_iso == ("" if attendu[0] == 0 else "FF01")


@pytest.mark.regle("RG-10")
@settings(max_examples=300, deadline=None)
@given(
    st.lists(
        st.one_of(
            st.from_regex(MOTIF_BIC, fullmatch=True),
            st.text(string.ascii_uppercase + string.digits + string.ascii_lowercase + " -", max_size=11),
        ),
        min_size=1,
        max_size=20,
    )
)
def test_format_bic_conforme_au_motif_iso(bics):
    for bic, resultat in zip(bics, controler_bic(bics), strict=True):
        contenu = bic.rstrip(" ")
        attendu_valide = contenu == "" or MOTIF_BIC.fullmatch(contenu) is not None
        assert resultat.valide == attendu_valide, bic
        assert resultat.code_iso == ("" if attendu_valide else "RC01")


@pytest.mark.regle("RG-06")
@settings(max_examples=200, deadline=None)
@given(st.lists(st.integers(min_value=0, max_value=99_999_999_999), min_size=1, max_size=20))
def test_tout_montant_de_0_01_au_maximum_est_accepte_et_zero_refuse(centimes):
    montants = [(f"{c:011d}", " ") for c in centimes]
    for c, resultat in zip(centimes, controler_montant(montants), strict=True):
        if c == 0:
            assert (resultat.rc, resultat.code_iso) == (31, "AM01")
        else:
            assert resultat.valide, c


def date_reelle(texte: str) -> bool:
    try:
        return datetime.strptime(texte, "%Y%m%d").year > 1600
    except ValueError:
        return False


@pytest.mark.regle("RG-16")
def test_date_conforme_au_calendrier():
    """Tous les jours possibles et impossibles de chaque sorte d'année :
    ordinaire, bissextile, séculaire ordinaire, séculaire bissextile, bornes."""
    dates = [f"{a:04d}{m:02d}{j:02d}" for a in (0, 1600, 1601, 1900, 2000, 2024, 2026, 2100, 2400, 9999)
             for m in range(14) for j in range(33)]
    for texte, resultat in zip(dates, controler_date(dates), strict=True):
        assert resultat.valide == date_reelle(texte), texte
