"""Calendrier T2 (fichier VIRCAL), base de la règle RG-16.

Dates de Pâques de référence : calendrier grégorien publié (2024 à 2028).
Fermetures de T2 : communiqué de la BCE du 14/12/2000.
"""

from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from virsepa import calendrier
from virsepa import enregistrements as e


@pytest.mark.regle("RG-16")
@pytest.mark.parametrize("annee, attendu", [
    (2024, date(2024, 3, 31)), (2025, date(2025, 4, 20)), (2026, date(2026, 4, 5)),
    (2027, date(2027, 3, 28)), (2028, date(2028, 4, 16)),
])
def test_paques_dates_publiees(annee, attendu):
    assert calendrier.paques(annee) == attendu


@pytest.mark.regle("RG-16")
@given(st.integers(min_value=1583, max_value=4099))
def test_paques_est_un_dimanche_entre_22_mars_et_25_avril(annee):
    p = calendrier.paques(annee)
    assert p.weekday() == 6
    assert date(annee, 3, 22) <= p <= date(annee, 4, 25)


@pytest.mark.regle("RG-16")
def test_jours_de_fermeture_2026():
    assert calendrier.fermetures_t2(2026) == {
        date(2026, 1, 1), date(2026, 4, 3), date(2026, 4, 6),
        date(2026, 5, 1), date(2026, 12, 25), date(2026, 12, 26)}
    # Jours fériés français que T2 ne connaît pas : ouvrables pour la chaîne.
    assert calendrier.est_ouvrable(date(2026, 7, 14))
    assert calendrier.est_ouvrable(date(2026, 5, 14))  # Ascension
    assert not calendrier.est_ouvrable(date(2026, 12, 5))  # samedi


@pytest.mark.regle("RG-16")
def test_fichier_vircal_jours_consecutifs():
    donnees = calendrier.enregistrements(date(2026, 12, 24), date(2027, 1, 4))
    taille = e.longueur(e.VIRCAL)
    assert len(donnees) == 12 * taille
    jours = [e.lire(e.VIRCAL, donnees[i:i + taille]) for i in range(0, len(donnees), taille)]
    dates = [j["CAL-DATE"] for j in jours]
    attendu = [int((date(2026, 12, 24) + timedelta(days=n)).strftime("%Y%m%d")) for n in range(12)]
    assert dates == attendu
    assert "".join(j["CAL-OUVRE"] for j in jours) == "ONNNOOOONNNO"
