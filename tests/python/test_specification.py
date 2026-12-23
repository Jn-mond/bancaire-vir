"""Le dossier de spécifications (docs/SPECIFICATION.md) dit la même chose que le code.

La version 1.0 du dossier avait vieilli sans que rien ne le signale. Ces tests
comparent ses tableaux au référentiel des règles, aux enregistrements, au JCL et
aux programmes. Ils ne jugent pas le texte : la relecture reste nécessaire."""

import csv
import re
from pathlib import Path

import pytest

from virsepa import chaine
from virsepa import enregistrements as e

pytestmark = pytest.mark.technique("dossier de spécifications comparé au code")

RACINE = Path(__file__).resolve().parents[2]
CODE = re.compile(r"\b(?:FF01|AM\d{2}|AG02|AC\d{2}|RC0[14]|RR0\d|MS03|TM01|DT01)\b")


def section(numero: int) -> str:
    texte = (RACINE / "docs/SPECIFICATION.md").read_text(encoding="utf-8")
    trouve = re.search(rf"(?ms)^## {numero}\. .*?(?=^## |\Z)", texte)
    assert trouve, f"section {numero} absente"
    return trouve.group()


def lignes(numero: int, premiere: str) -> list[list[str]]:
    """Lignes de tableau de la section dont la première cellule suit le motif."""
    cellules = [[c.strip().strip("`") for c in ligne.strip().strip("|").split("|")]
                for ligne in section(numero).splitlines() if ligne.startswith("|")]
    trouvees = [c for c in cellules if re.fullmatch(premiere, c[0])]
    assert trouvees, f"section {numero} : aucune ligne {premiere}"
    return trouvees


def sources() -> str:
    fichiers = [*RACINE.glob("src/batch/*.cbl"), *RACINE.glob("src/cobol/*.cbl"),
                RACINE / "src/python/virsepa/remise.py"]
    return "\n".join(f.read_text(encoding="utf-8") for f in fichiers)


def test_toutes_les_regles_dans_l_ordre():
    with open(RACINE / "specs/regles.csv", encoding="utf-8", newline="") as f:
        attendues = [ligne["regle"] for ligne in csv.DictReader(f, delimiter=";")]
    assert [c[0] for c in lignes(5, r"RG-\d{2}")] == attendues


def test_codes_de_rejet_employes_ou_reserves():
    dans_le_code = set(re.findall(rf"""['"]({CODE.pattern})['"]""", sources()))
    employes = {c[0] for c in lignes(6, CODE.pattern) if c[2] != "Réservé"}
    assert employes == dans_le_code


def test_codes_des_regles_et_regles_des_codes():
    par_regle = {(rg, code) for rg, _, _, sanction, _ in lignes(5, r"RG-\d{2}") for code in CODE.findall(sanction)}
    par_code = {(rg, c[0]) for c in lignes(6, CODE.pattern) for rg in re.findall(r"RG-\d{2}", c[2])}
    assert par_regle == par_code


def test_disposition_de_virtrn():
    attendue = [[f"{debut}-{fin}" if fin > debut else str(debut), zone.nom, zone.pic]
                for zone, (debut, fin) in zip(e.VIRTRN, e.positions(e.VIRTRN).values(), strict=True)]
    assert [c[:3] for c in lignes(7, r"\d+(-\d+)?")] == attendue


def test_longueurs_des_enregistrements():
    ecrites = {c[0]: int(c[1].replace(" ", "")) for c in lignes(7, r"CPVIR[A-Z]{3}")}
    assert ecrites == {f"CP{nom}": e.longueur(dispo) for nom, dispo in e.DISPOSITIONS.items()}


def test_parametres():
    assert [c[0] for c in lignes(7, r"PRM-[A-Z-]+")] == [z.nom for z in e.VIRPRM if z.nom != "FILLER"]


def test_etapes_du_jcl():
    jcl = (RACINE / "jcl/VIRJ0100.jcl").read_text(encoding="utf-8")
    attendues = re.findall(r"(?m)^//(STEP\d{3})\s+EXEC PGM=(\w+)", jcl)
    assert [(c[0], c[1]) for c in lignes(4, r"STEP\d{3}")] == attendues


def test_codes_retour():
    assert [int(c[0]) for c in lignes(4, r"\d+")] == list(chaine.CODES_RETOUR)


@pytest.mark.parametrize("programme, capacites", [("PGVIRCTL", {4000, 5000, 20000}), ("PGVIRIMP", {20000})])
def test_capacites(programme, capacites):
    source = (RACINE / f"src/batch/{programme}.cbl").read_text(encoding="utf-8")
    tables = {int(n) for n in re.findall(r"OCCURS (?:1 TO )?(\d+) TIMES", source)}
    ecrites = {int(c[1].replace(" ", "")) for c in lignes(4, r"Table .*") if c[2] == programme}
    assert tables == capacites == ecrites
