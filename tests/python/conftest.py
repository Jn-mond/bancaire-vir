import csv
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
    config.addinivalue_line(
        "markers", "technique(raison): test qui ne vérifie aucune règle de gestion, et pourquoi"
    )


def defaut_d_etiquette(item, connues: set[str]) -> str | None:
    """Un test cite des règles connues, ou donne sa raison technique (spécification, section 8)."""
    regles = [marque.args for marque in item.iter_markers("regle")]
    raisons = [marque.args for marque in item.iter_markers("technique")]
    if regles and raisons:
        return "regle et technique à la fois"
    if not regles and not raisons:
        return "ni règle, ni raison technique"
    for args in regles:
        if not args:
            return "regle sans numéro"
        if inconnues := [str(rg) for rg in args if rg not in connues]:
            return f"règle inconnue : {', '.join(inconnues)}"
    if any(len(args) != 1 or not str(args[0]).strip() for args in raisons):
        return "technique sans raison"
    return None


def pytest_collection_modifyitems(items):
    with open(RACINE / "specs/regles.csv", encoding="utf-8", newline="") as f:
        connues = {ligne["regle"] for ligne in csv.DictReader(f, delimiter=";")}
    defauts = [f"{item.nodeid} : {defaut}" for item in items if (defaut := defaut_d_etiquette(item, connues))]
    if defauts:
        raise pytest.UsageError("tests mal étiquetés :", *defauts)


@pytest.fixture
def etat(tmp_path) -> Path:
    """État initial de la chaîne (jeu_essai) : comptes, calendrier T2, paramètres."""
    from jeu_essai import etat_initial

    return etat_initial(tmp_path / "etat")
