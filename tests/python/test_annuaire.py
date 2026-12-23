"""Lot 4 : annuaire des banques et déduction du BIC à partir de l'IBAN (RG-22)."""

from __future__ import annotations

import random

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from schwifty import IBAN

from virsepa import annuaire, generateur


@pytest.mark.regle("RG-22")
@pytest.mark.parametrize("iban, bic", [
    ("DE89370400440532013000", "DEMCDEF0"),
    ("BE68539007547034", "DEMEBEB0"),
    ("FR7630006000011234567890189", "TRNVFRP0"),
])
def test_bic_deduit_de_l_iban(iban, bic):
    assert annuaire.bic_de(iban) == bic


@pytest.mark.regle("RG-22")
def test_banque_absente_de_l_annuaire():
    assert annuaire.bic_de("NL91ABNA0417164300") is None
    assert annuaire.bic_de("XX1234567890123456") is None


@pytest.mark.regle("RG-22")
@pytest.mark.parametrize("iban, attendu", [
    ("FR1420041010050500013M02606", "20041"),
    ("IT60X0542811101000000123456", "05428"),
    ("ES9121000418450200051332", "2100"),
])
def test_code_banque_lu_aux_positions_du_registre(iban, attendu):
    assert annuaire.code_banque(iban) == attendu


@pytest.mark.regle("RG-22")
@pytest.mark.parametrize("iban, attendu", [
    ("FR1420041010050500013M02606", True),
    ("FR1420041010050500013M02607", False),  # clé fausse
    ("FR1420041010050500013M0260", False),   # longueur
    ("FR14A0041010050500013M02606", False),  # lettre dans un segment 5!n
    ("XX1234567890123456", False),           # pays hors registre
])
def test_iban_bien_forme_comme_spviriba(iban, attendu):
    assert annuaire.iban_bien_forme(iban) is attendu


@pytest.mark.regle("RG-22")
def test_bic_de_l_annuaire_au_format_iso_9362_et_de_test():
    for pays in ("FR", "DE", "BE", "ES", "IT", "NL"):
        for banque in annuaire.banques(pays):
            assert len(banque.bic) in (8, 11) and banque.bic[4:6] == pays
            assert banque.bic[7] == "0", f"{banque.bic} n'est pas un BIC de test"


@pytest.mark.regle("RG-22")
@settings(max_examples=60, deadline=None)
@given(st.integers(min_value=0, max_value=100_000),
       st.sampled_from(["FR", "DE", "BE", "ES", "IT", "NL"]))
def test_iban_generes_tous_deductibles(graine, pays):
    """Le générateur ne tire que des banques de l'annuaire : une remise de
    démonstration n'a jamais de rejet RG-22."""
    iban = generateur.iban_pays(pays, random.Random(graine))
    assert IBAN(iban).country_code == pays
    assert annuaire.iban_bien_forme(iban)
    assert annuaire.bic_de(iban) is not None
