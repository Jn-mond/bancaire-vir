"""Aucun test anonyme : chaque test cite une règle, ou dit pourquoi il est technique.

Dossier de spécifications, section 8. Le contrôle est fait par conftest.py pour
les tests Python, par tools/tracabilite.py pour les scénarios et les cas COBOL."""

import shutil
import subprocess
import sys

import pytest

from conftest import RACINE

sys.path.insert(0, str(RACINE / "tools"))
import tracabilite

pytestmark = pytest.mark.technique("contrôle de la traçabilité des tests")

SCENARIOS = """# language: fr
Fonctionnalité: Essai

  @RG-01
  Scénario: avec règle
    Quand rien

  Scénario: sans règle
    Quand rien

  @lent
  Plan du Scénario: plan sans règle
    Quand <x>
    Exemples:
      | x |
      | 1 |
"""


def lancer_pytest(tmp_path, source: str) -> subprocess.CompletedProcess:
    """Lance pytest sur un fichier d'essai, avec le conftest.py du projet."""
    dossier = tmp_path / "tests" / "python"
    dossier.mkdir(parents=True)
    (tmp_path / "specs").mkdir()
    shutil.copy(RACINE / "specs/regles.csv", tmp_path / "specs")
    shutil.copy(RACINE / "tests/python/conftest.py", dossier)
    (dossier / "test_essai.py").write_text("from pytest import mark\n" + source, encoding="utf-8")
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(dossier)],
                          cwd=tmp_path, capture_output=True, text=True)


def test_regle_ou_raison_technique_acceptees(tmp_path):
    fait = lancer_pytest(tmp_path, """
@mark.regle("RG-01", "RG-02")
def test_a(): pass

@mark.technique("outil d'essai")
def test_b(): pass

@mark.regle("RG-01")
class TestC:
    def test_c(self): pass
""")
    assert fait.returncode == 0, fait.stdout + fait.stderr
    assert "3 passed" in fait.stdout


def test_chaque_defaut_arrete_pytest_et_nomme_le_test(tmp_path):
    fait = lancer_pytest(tmp_path, """
def test_anonyme(): pass

@mark.regle()
def test_regle_vide(): pass

@mark.regle("RG-99")
def test_regle_inconnue(): pass

@mark.technique()
def test_sans_raison(): pass

@mark.technique("  ")
def test_raison_vide(): pass

@mark.regle("RG-01")
@mark.technique("outil")
def test_les_deux(): pass

@mark.regle("RG-01")
def test_correct(): pass
""")
    sortie = fait.stdout + fait.stderr
    assert fait.returncode != 0 and "passed" not in sortie
    for nom in ("anonyme", "regle_vide", "regle_inconnue", "sans_raison", "raison_vide", "les_deux"):
        assert f"::test_{nom} :" in sortie, nom
    assert "test_correct" not in sortie


def test_scenario_sans_regle_signale():
    assert tracabilite.scenarios_sans_regle(SCENARIOS) == ["sans règle", "plan sans règle"]


def test_cas_cobol_sans_regle_signale():
    source = """
           05 FILLER PIC X(40) VALUE 'RG-10 BIC absent'.
      *    05 FILLER PIC X(40) VALUE 'commentaire'.
           05 FILLER PIC X(40) VALUE
              'longueur 9'.
"""
    assert tracabilite.cas_cobol(source) == ["RG-10 BIC absent", "longueur 9"]
    assert tracabilite.cas_cobol_sans_regle(source) == ["longueur 9"]
    assert tracabilite.cas_cobol_sans_regle("       IDENTIFICATION DIVISION.\n") == ["aucun cas trouvé"]
