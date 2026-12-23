"""Appel des modules COBOL de contrôle depuis Python, via le pilote PGVIRPIL.

Toutes les demandes d'un lot passent dans un seul lancement du pilote :
une ligne « FONC;donnée » par demande sur l'entrée standard, une ligne
« FONC;RC;CODE;POSITION » en sortie.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
BUILD = RACINE / "build"
PILOTE = BUILD / "PGVIRPIL"


@dataclass(frozen=True)
class Resultat:
    rc: int
    code_iso: str
    position: int = 0

    @property
    def valide(self) -> bool:
        return self.rc == 0


def _executer(fonction: str, donnees: list[str], largeur: int) -> list[Resultat]:
    for donnee in donnees:
        if len(donnee) > largeur or "\n" in donnee:
            raise ValueError(f"donnée non transmissible au pilote : {donnee!r}")
    entree = "".join(f"{fonction};{d}\n" for d in donnees) + "*FIN*\n"
    env = dict(os.environ, COB_LIBRARY_PATH=str(BUILD))
    sortie = subprocess.run(
        [str(PILOTE)], input=entree, capture_output=True, text=True,
        check=True, env=env, timeout=120,
    ).stdout.splitlines()
    if len(sortie) != len(donnees):
        raise RuntimeError(f"{len(donnees)} demandes, {len(sortie)} réponses")
    resultats = []
    for ligne in sortie:
        _, rc, code, position = ligne.split(";")
        resultats.append(Resultat(int(rc), code.strip(), int(position)))
    return resultats


def controler(ibans: list[str]) -> list[Resultat]:
    """RG-07 / RG-08 : contrôle IBAN (SPVIRIBA)."""
    return _executer("IBAN", ibans, 34)


def controler_bic(bics: list[str]) -> list[Resultat]:
    """RG-10 : format BIC (SPVIRBIC)."""
    return _executer("BIC ", bics, 11)


def controler_montant(montants: list[tuple[str, str]]) -> list[Resultat]:
    """RG-06 : montant (SPVIRMNT). Chaque montant = (11 chiffres, indicateur)."""
    return _executer("MNT ", [m + i for m, i in montants], 12)


def controler_texte(textes: list[str], identifiant: bool = False) -> list[Resultat]:
    """RG-12 : jeu de caractères (SPVIRCAR), texte libre ou identifiant."""
    return _executer("CARI" if identifiant else "CARL", textes, 140)
