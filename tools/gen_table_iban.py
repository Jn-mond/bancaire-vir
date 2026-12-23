"""Génère le copybook CPVIRIBT (table des formats IBAN par pays).

Source des données : registre IBAN publié par SWIFT, autorité
d'enregistrement de la norme ISO 13616 (référence R5 du dossier de
spécifications). Les données sont lues dans le fichier
iban_registry/generated.json du paquet Python « schwifty », qui reprend
ce registre. Les territoires qui utilisent le préfixe d'un autre pays
(GF, RE, JE…) sont écartés : ils ne sont pas des préfixes IBAN.

Usage : python tools/gen_table_iban.py > src/copy/CPVIRIBT.cpy
"""

from __future__ import annotations

import json
import re
import sys
from importlib import metadata
from importlib.resources import files

LONGUEUR_FORMAT = 24


def charger_registre() -> list[tuple[str, int, str]]:
    brut = json.loads(
        files("schwifty").joinpath("iban_registry/generated.json").read_text("utf-8")
    )
    pays = []
    for code, fiche in brut.items():
        if not fiche["iban_spec"].startswith(code + "2!n"):
            continue  # territoire rattaché à un autre préfixe
        bban = fiche["bban_spec"]
        if not re.fullmatch(r"(\d+![nac])+", bban):
            raise ValueError(f"format BBAN inattendu pour {code} : {bban}")
        if len(bban) > LONGUEUR_FORMAT:
            raise ValueError(f"format BBAN trop long pour {code} : {bban}")
        longueur = fiche["iban_length"]
        somme = sum(int(n) for n in re.findall(r"(\d+)!", bban))
        if somme + 4 != longueur:
            raise ValueError(f"longueurs incohérentes pour {code}")
        pays.append((code, longueur, bban))
    return sorted(pays)


def produire(pays: list[tuple[str, int, str]]) -> str:
    version = metadata.version("schwifty")
    lignes = [
        "      *" + "-" * 64,
        "      * CPVIRIBT - TABLE DES FORMATS IBAN PAR PAYS (ISO 13616)",
        "      * FICHIER GENERE PAR tools/gen_table_iban.py : NE PAS MODIFIER",
        "      * SOURCE : REGISTRE IBAN SWIFT, VIA SCHWIFTY " + version,
        f"      * {len(pays)} PAYS, TRIES PAR CODE (SEARCH ALL)",
        "      * ENREGISTREMENT : CODE PAYS X(2), LONGUEUR IBAN 9(2),",
        "      *                  FORMAT BBAN X(24) (NOTATION DU REGISTRE)",
        "      *" + "-" * 64,
        "       01  VIB-TABLE-VALEURS.",
    ]
    for code, longueur, bban in pays:
        valeur = f"{code}{longueur:02d}{bban:<{LONGUEUR_FORMAT}}"
        lignes.append(f"           05 FILLER PIC X(28) VALUE '{valeur}'.")
    lignes += [
        "       01  VIB-TABLE REDEFINES VIB-TABLE-VALEURS.",
        f"           05 VIB-PAYS OCCURS {len(pays)} TIMES",
        "                 ASCENDING KEY IS VIB-PAYS-CODE",
        "                 INDEXED BY VIB-IX.",
        "              10 VIB-PAYS-CODE      PIC X(2).",
        "              10 VIB-PAYS-LONGUEUR  PIC 9(2).",
        "              10 VIB-PAYS-BBAN      PIC X(24).",
    ]
    for ligne in lignes:
        if len(ligne) > 72:
            raise ValueError(f"ligne au-delà de la colonne 72 : {ligne}")
    return "\n".join(lignes) + "\n"


if __name__ == "__main__":
    sys.stdout.write(produire(charger_registre()))
