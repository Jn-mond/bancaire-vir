"""Matrice de traçabilité règles de gestion <-> tests.

Lit specs/regles.csv (référentiel des règles et leur statut), puis
cherche les numéros RG-xx dans les trois familles de tests :
  - tests unitaires COBOL      tests/cobol/*.cbl  (nom des cas)
  - tests de propriétés        tests/python/*.py  (marqueur pytest « regle »)
  - scénarios Gherkin          specs/*.feature    (étiquettes @RG-xx)

Écrit docs/tracabilite.md et échoue (code 1) si :
  - une règle « livree » ou « en_cours » n'a aucun test ;
  - un test cite une règle absente du référentiel ;
  - un scénario ou un cas de test COBOL ne cite aucune règle.
Les tests Python sans règle sont refusés par tests/python/conftest.py.
"""

from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

from behave.parser import parse_feature

RACINE = Path(__file__).resolve().parents[1]
MOTIF = re.compile(r"RG-\d{2}")


def lire_regles() -> dict[str, dict[str, str]]:
    with open(RACINE / "specs/regles.csv", encoding="utf-8", newline="") as f:
        return {ligne["regle"]: ligne for ligne in csv.DictReader(f, delimiter=";")}


def collecter() -> dict[str, dict[str, set[str]]]:
    couverture: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for chemin in sorted((RACINE / "tests/cobol").glob("*.cbl")):
        for ligne in chemin.read_text(encoding="utf-8").splitlines():
            if ligne[6:7] == "*":
                continue  # commentaire COBOL
            for rg in MOTIF.findall(ligne):
                couverture[rg]["COBOL"].add(chemin.name)
    for chemin in sorted((RACINE / "tests/python").glob("test_*.py")):
        texte = chemin.read_text(encoding="utf-8")
        for marqueur in re.findall(r"pytest\.mark\.regle\(([^)]*)\)", texte):
            for rg in MOTIF.findall(marqueur):
                couverture[rg]["Propriétés"].add(chemin.name)
    for chemin in sorted((RACINE / "specs").glob("*.feature")):
        for etiquette in re.findall(r"@(RG-\d{2})", chemin.read_text(encoding="utf-8")):
            couverture[etiquette]["Gherkin"].add(chemin.name)
    return couverture


def scenarios_sans_regle(texte: str) -> list[str]:
    """Noms des scénarios et plans de scénario sans étiquette @RG-xx, héritage compris."""
    anonymes = [s.name.split(" -- @")[0]  # behave ajoute « -- @1.1 » au nom d'un exemple
                for s in parse_feature(texte).walk_scenarios(with_outlines=True)
                if not any(MOTIF.fullmatch(etiquette) for etiquette in s.effective_tags)]
    return list(dict.fromkeys(anonymes))


def cas_cobol(source: str) -> list[str]:
    """Libellés des cas d'un programme de test : les constantes PIC X(40)."""
    code = "\n".join(ligne for ligne in source.splitlines() if ligne[6:7] != "*")
    return re.findall(r"PIC X\(40\)\s+VALUE\s+'([^']*)'", code)


def cas_cobol_sans_regle(source: str) -> list[str]:
    cas = cas_cobol(source)
    return [libelle for libelle in cas if not MOTIF.match(libelle)] if cas else ["aucun cas trouvé"]


def main() -> int:
    regles = lire_regles()
    couverture = collecter()
    erreurs = []
    familles = ["COBOL", "Propriétés", "Gherkin"]
    lignes = [
        "# Matrice de traçabilité règles ↔ tests",
        "",
        f"Générée par `tools/tracabilite.py` le {date.today():%d/%m/%Y}.",
        "",
        "| Règle | Libellé | Lot | Statut | " + " | ".join(familles) + " |",
        "| --- | --- | --- | --- | " + " | ".join("---" for _ in familles) + " |",
    ]
    for rg, regle in regles.items():
        tests = couverture.get(rg, {})
        cellules = [", ".join(sorted(tests.get(f, []))) or "—" for f in familles]
        lignes.append(
            f"| {rg} | {regle['libelle']} | {regle['lot']} | {regle['statut']} | "
            + " | ".join(cellules)
            + " |"
        )
        if regle["statut"] in ("livree", "en_cours") and not tests:
            erreurs.append(f"{rg} ({regle['statut']}) n'a aucun test")
    for rg in sorted(set(couverture) - set(regles)):
        erreurs.append(f"{rg} est cité par un test mais absent de specs/regles.csv")
    for motif, sans_regle in (("specs/*.feature", scenarios_sans_regle), ("tests/cobol/UT*.cbl", cas_cobol_sans_regle)):
        for chemin in sorted(RACINE.glob(motif)):
            for nom in sans_regle(chemin.read_text(encoding="utf-8")):
                erreurs.append(f"{chemin.name}, « {nom} » : aucune règle citée")

    (RACINE / "docs/tracabilite.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    livrees = sum(r["statut"] == "livree" for r in regles.values())
    print(f"Règles : {len(regles)} au référentiel, {livrees} livrée(s).")
    for erreur in erreurs:
        print("ERREUR :", erreur)
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main())
