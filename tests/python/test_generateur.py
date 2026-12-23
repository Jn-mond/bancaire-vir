"""Générateur de remises synthétiques : les remises produites sont valides
au sens du schéma EPC et leurs IBAN français ont une clé RIB juste."""

import pytest
from lxml import etree
from schwifty import IBAN

from conftest import RACINE
from virsepa import generateur

pytestmark = pytest.mark.technique("générateur de remises d'essai")

XSD = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd")))


def test_cle_rib_de_l_exemple_du_registre():
    assert generateur.cle_rib("20041", "01005", "0500013M026") == "06"


def test_iban_generes_valides():
    import random
    rng = random.Random(7)
    for _ in range(200):
        iban = generateur.iban_fr(rng)
        assert IBAN(iban).country_code == "FR"
        assert generateur.cle_rib(iban[4:9], iban[9:14], iban[14:25]) == iban[25:27]


def test_remise_generee_conforme_au_schema_epc():
    for graine in range(20):
        remise = generateur.generer(nb_lots=3, nb_tx=5, graine=graine)
        XSD.assertValid(etree.fromstring(generateur.vers_xml(remise)))


def test_generation_reproductible():
    a = generateur.vers_xml(generateur.generer(2, 4, graine=11))
    b = generateur.vers_xml(generateur.generer(2, 4, graine=11))
    assert a == b
