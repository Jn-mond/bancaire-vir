import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "regle(*rg): règles de gestion RG-xx vérifiées par le test"
    )
