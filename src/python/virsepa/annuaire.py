"""Annuaire des banques : déduction du BIC à partir de l'IBAN (RG-22).

Depuis 2016, le client d'une banque de la zone SEPA peut donner le seul IBAN
du bénéficiaire (règlement (UE) 260/2012, article 5, paragraphe 7). La
banque du donneur d'ordre doit alors trouver elle-même le BIC de la banque
du bénéficiaire, que le message interbancaire pacs.008 exige. Les banques
s'appuient pour cela sur un annuaire de référence (en pratique, le fichier
« IBAN Plus » de SWIFT). Le projet en tient une version synthétique,
data/ref/VIRBQE.csv : pays, identifiant national de banque, BIC.

Les BIC de l'annuaire sont des BIC de test (deuxième caractère du code
localité à 0, ISO 9362) : aucun ne désigne une banque réelle.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from pathlib import Path

RACINE = Path(__file__).resolve().parents[3]
ANNUAIRE = RACINE / "data/ref/VIRBQE.csv"
REGISTRE = json.loads(files("schwifty").joinpath("iban_registry/generated.json").read_text("utf-8"))
_CLASSES = {"n": "[0-9]", "a": "[A-Z]", "c": "[A-Za-z0-9]"}


@dataclass(frozen=True)
class Banque:
    pays: str
    code: str
    bic: str
    nom: str


@cache
def _charger(chemin: Path = ANNUAIRE) -> dict[tuple[str, str], Banque]:
    with open(chemin, encoding="utf-8", newline="") as f:
        lignes = csv.DictReader(f, delimiter=";")
        annuaire = [Banque(ligne["pays"], ligne["code_banque"], ligne["bic"], ligne["nom"]) for ligne in lignes]
    return {(b.pays, b.code): b for b in annuaire}


def banques(pays: str) -> list[Banque]:
    """Banques de l'annuaire pour un pays, dans l'ordre du fichier."""
    return [b for (p, _), b in _charger().items() if p == pays]


def code_banque(iban: str) -> str | None:
    """Identifiant national de la banque, lu aux positions du registre SWIFT."""
    entree = REGISTRE.get(iban[:2])
    if entree is None or "bank_code" not in entree["positions"]:
        return None
    debut, fin = entree["positions"]["bank_code"]
    return iban[4 + debut:4 + fin]


def iban_bien_forme(iban: str) -> bool:
    """Pays du registre, longueur, structure du BBAN et clé MOD 97-10.

    Mêmes contrôles que le sous-programme SPVIRIBA (RG-07). Un IBAN mal formé
    n'est pas soumis à RG-22 : le moteur le rejettera AC01."""
    entree = REGISTRE.get(iban[:2])
    if entree is None or len(iban) != entree["iban_length"] or not iban[2:4].isdigit():
        return False
    motif = "".join(f"{_CLASSES[t]}{{{n}}}" for n, t in re.findall(r"(\d+)!([nac])", entree["bban_spec"]))
    if not re.fullmatch(motif, iban[4:]):
        return False
    return int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4])) % 97 == 1


def bic_de(iban: str) -> str | None:
    """BIC de la banque qui tient le compte, ou None si l'annuaire l'ignore."""
    code = code_banque(iban)
    banque = _charger().get((iban[:2], code)) if code else None
    return banque.bic if banque else None
