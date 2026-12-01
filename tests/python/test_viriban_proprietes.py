"""RG-07 / RG-08 : tests de propriétés du contrôle IBAN (Hypothesis).

Les IBAN valides sont construits pays par pays à partir de la table
VIRIBTB (format BBAN du registre), avec une clé calculée selon
ISO 7064 MOD 97-10. La bibliothèque schwifty sert d'oracle
indépendant : elle doit donner le même verdict que le module COBOL.
"""

from __future__ import annotations

import re
import string
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from schwifty import IBAN
from schwifty.exceptions import SchwiftyException

from pilote_viriban import RACINE, controler

pytestmark = pytest.mark.regle("RG-07", "RG-08")

TYPES = {
    "n": string.digits,
    "a": string.ascii_uppercase,
    "c": string.ascii_uppercase + string.digits,
}


def lire_table() -> dict[str, tuple[int, str]]:
    texte = (RACINE / "src/copy/VIRIBTB.cpy").read_text()
    table = {}
    for code, longueur, bban in re.findall(r"VALUE '([A-Z]{2})(\d{2})(\S+)\s*'", texte):
        table[code] = (int(longueur), bban)
    return table


TABLE = lire_table()


def cle(pays: str, bban: str) -> str:
    chiffres = "".join(str(int(c, 36)) for c in bban + pays + "00")
    return f"{98 - int(chiffres) % 97:02d}"


@st.composite
def iban_valide(draw) -> str:
    pays = draw(st.sampled_from(sorted(TABLE)))
    _, format_bban = TABLE[pays]
    bban = ""
    for nombre, type_car in re.findall(r"(\d+)!([nac])", format_bban):
        bban += draw(st.text(TYPES[type_car], min_size=int(nombre), max_size=int(nombre)))
    return pays + cle(pays, bban) + bban


def schwifty_valide(iban: str) -> bool:
    try:
        IBAN(iban)
    except SchwiftyException:
        return False
    return True


def test_table_couvre_tous_les_pays_du_registre():
    assert len(TABLE) == 89
    assert TABLE["FR"] == (27, "5!n5!n11!c2!n")


@settings(max_examples=300, deadline=None)
@given(st.lists(iban_valide(), min_size=1, max_size=20))
def test_tout_iban_construit_selon_le_registre_est_accepte(ibans):
    for iban, resultat in zip(ibans, controler(ibans)):
        assert resultat.valide, iban
        assert resultat.code_iso == ""
        assert schwifty_valide(iban), iban


@settings(max_examples=300, deadline=None)
@given(iban_valide(), st.data())
def test_toute_substitution_d_un_caractere_est_rejetee(iban, data):
    position = data.draw(st.integers(min_value=0, max_value=len(iban) - 1))
    remplacant = data.draw(
        st.sampled_from(string.ascii_uppercase + string.digits).filter(
            lambda c: c != iban[position]
        )
    )
    altere = iban[:position] + remplacant + iban[position + 1 :]
    [resultat] = controler([altere])
    assert not resultat.valide, altere
    assert resultat.code_iso == "AC01"
    assert schwifty_valide(altere) == resultat.valide


@settings(max_examples=200, deadline=None)
@given(st.text(string.ascii_uppercase + string.digits + " -/", max_size=34))
def test_verdict_identique_a_l_oracle_sur_des_chaines_quelconques(chaine):
    chaine = chaine.rstrip()
    [resultat] = controler([chaine])
    if chaine.isalnum() and chaine[:2] in TABLE:
        assert resultat.valide == schwifty_valide(chaine), chaine
    else:
        # schwifty retire les espaces avant contrôle ; la chaîne, elle,
        # exige le format électronique (RC 16 pour un espace interne).
        assert not resultat.valide, chaine
