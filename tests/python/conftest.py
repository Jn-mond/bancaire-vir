import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(RACINE / "src" / "python"))


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "regle(*rg): règles de gestion RG-xx vérifiées par le test"
    )


@pytest.fixture
def etat(tmp_path) -> Path:
    """État initial de la chaîne (jeu_essai) : comptes, calendrier T2, paramètres."""
    from jeu_essai import etat_initial

    return etat_initial(tmp_path / "etat")
