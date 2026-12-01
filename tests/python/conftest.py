import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(RACINE / "src" / "python"))


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "regle(*rg): règles de gestion RG-xx vérifiées par le test"
    )
