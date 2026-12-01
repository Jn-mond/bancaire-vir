"""Appel du module COBOL VIRIBAN depuis Python, via le pilote VIRIBTD.

Tous les IBAN d'un lot passent dans un seul lancement du pilote :
une ligne par IBAN sur l'entrée standard, une ligne « RC;CODE;IBAN »
en sortie.
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
BUILD = RACINE / "build"
PILOTE = BUILD / "VIRIBTD"


@dataclass(frozen=True)
class Resultat:
    rc: int
    code_iso: str

    @property
    def valide(self) -> bool:
        return self.rc == 0


def controler(ibans: list[str]) -> list[Resultat]:
    for iban in ibans:
        if len(iban) > 34 or "\n" in iban:
            raise ValueError(f"IBAN non transmissible au pilote : {iban!r}")
    entree = "".join(f"{iban}\n" for iban in ibans) + "*FIN*\n"
    env = dict(os.environ, COB_LIBRARY_PATH=str(BUILD))
    sortie = subprocess.run(
        [str(PILOTE)],
        input=entree,
        capture_output=True,
        text=True,
        check=True,
        env=env,
        timeout=120,
    ).stdout.splitlines()
    if len(sortie) != len(ibans):
        raise RuntimeError(f"{len(ibans)} IBAN envoyés, {len(sortie)} réponses")
    resultats = []
    for ligne in sortie:
        rc, code, _ = ligne.split(";", 2)
        resultats.append(Resultat(int(rc), code.strip()))
    return resultats
