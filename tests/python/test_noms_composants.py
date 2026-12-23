"""Les noms des composants suivent la norme (docs/NORMES_CODAGE.md, ADR 0013).

Type (2) + application (3) + objet (3) : PG programme principal, SP
sous-programme, CP copie, UT test unitaire. PS est réservé aux procédures
stockées Db2."""

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.technique("norme de nommage, ADR 0013")

RACINE = Path(__file__).resolve().parents[2]
# Programmes fournis par z/OS, appelés par le JCL.
UTILITAIRES = {"SORT", "ICETOOL"}


def noms(motif: str) -> set[str]:
    trouves = {f.stem for f in RACINE.glob(motif)}
    assert trouves, motif
    return trouves


def programmes_du_jcl() -> set[str]:
    textes = [f.read_text(encoding="utf-8") for f in sorted(RACINE.glob("jcl/*.jcl"))]
    return set(re.findall(r"(?m)^//\w+ +EXEC PGM=(\w+)", "\n".join(textes))) - UTILITAIRES


def instructions(motif: str) -> dict[str, str]:
    """Source de chaque programme, sans les lignes de commentaire."""
    return {f.stem: "\n".join(ligne for ligne in f.read_text(encoding="utf-8").splitlines() if ligne[6:7] != "*")
            for f in RACINE.glob(motif)}


@pytest.mark.parametrize("motif, types", [
    ("src/batch/*.cbl", "PG"), ("src/cobol/*.cbl", "SP"), ("src/copy/*.cpy", "CP"), ("tests/cobol/*.cbl", "UT|PG"),
])
def test_forme_des_noms(motif, types):
    assert [n for n in sorted(noms(motif)) if not re.fullmatch(rf"(?:{types})VIR[A-Z0-9]{{3}}", n)] == []


def test_program_id_egal_au_nom_du_fichier():
    for nom, source in {**instructions("src/*/*.cbl"), **instructions("tests/cobol/*.cbl")}.items():
        assert re.findall(r"PROGRAM-ID\. +(\w+)\.", source) == [nom]


def test_six_caracteres_uniques_entre_programmes_et_sous_programmes():
    principaux = noms("src/batch/*.cbl") | noms("tests/cobol/PG*.cbl") | programmes_du_jcl()
    assert {n[2:] for n in principaux} & {n[2:] for n in noms("src/cobol/*.cbl")} == set()


def test_le_jcl_ne_lance_que_des_programmes_principaux():
    lances = programmes_du_jcl()
    assert [n for n in sorted(lances) if not re.fullmatch(r"PGVIR[A-Z0-9]{3}", n)] == []
    assert noms("src/batch/*.cbl") <= lances


def test_un_sous_programme_a_sa_copie_et_son_test():
    for nom, source in instructions("src/cobol/*.cbl").items():
        assert re.search(rf"(?m)^ +COPY CP{nom[2:]}\.", source), nom
        assert (RACINE / f"tests/cobol/UT{nom[2:]}.cbl").exists(), nom


def test_lignes_dans_les_colonnes_lues_par_zos():
    """COBOL ignore le texte après la colonne 72 ; en JCL, la colonne 72 est celle de la suite."""
    trop_longues = [f"{f.name}:{n}" for motif, limite in (("src/*/*.c[bp][ly]", 72), ("tests/cobol/*.cbl", 72),
                                                          ("jcl/*.jcl", 71))
                    for f in RACINE.glob(motif)
                    for n, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1) if len(ligne) > limite]
    assert trop_longues == []


def test_call_et_copy_designent_des_composants_du_bon_type():
    sources = "\n".join([*instructions("src/*/*.cbl").values(), *instructions("tests/cobol/*.cbl").values()])
    assert set(re.findall(r"CALL +'(\w+)'", sources)) == noms("src/cobol/*.cbl")
    assert set(re.findall(r"(?m)^ +COPY +(\w+)", sources)) == noms("src/copy/*.cpy")
