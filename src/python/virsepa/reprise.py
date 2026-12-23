"""Reprise de l'entrepôt des versions 0.4.x (ADR 0009).

VIRTRN passe de 610 à 2 000 octets. Le seul fichier permanent concerné est
VIRATT, les virements entreposés. Ce programme, lancé une fois à
l'installation de la version 0.5.0, crée une nouvelle génération où VIRATT est
au nouveau format ; les autres fichiers permanents sont copiés tels quels et
l'ancienne génération reste intacte. Les 604 premiers octets de chaque
virement ne changent pas ; la partie de l'adresse que les versions 0.4.x ne
gardaient pas reste vide.

Rien n'est converti au moindre doute : un entrepôt coupé, décalé ou d'un
autre format arrête la reprise sans rien écrire. La relancer est sans effet.

Usage :
    python -m virsepa.reprise <dossier de l'état>
Code retour : 0 entrepôt converti, ou rien à convertir ; 12 erreur.
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from virsepa import chaine
from virsepa import enregistrements as e

_FIN_COMMUNE = [z.nom for z in e.VIRTRN].index("TRN-DATE-EXEC") + 1
VIRTRN_04 = (*e.VIRTRN[:_FIN_COMMUNE], e.Zone("FILLER", 6))


def _convertir(octets: bytes) -> bytes:
    """Un virement de 610 octets, relu et vérifié, au format courant."""
    valeurs = e.lire(VIRTRN_04, octets)
    # Relu puis réécrit, il doit redonner les mêmes octets : cela écarte un
    # numérique mal formé, un décalage ou une réserve déjà employée.
    if e.ecrire(VIRTRN_04, valeurs) != octets:
        raise ValueError("format inconnu")
    if valeurs["TRN-ORIGINE"] not in ("R", "E"):
        raise ValueError(f"origine {valeurs['TRN-ORIGINE']!r} inconnue")
    for zone in ("TRN-REQ-DATE", "TRN-DATE-EXEC"):
        datetime.strptime(f"{valeurs[zone]:08d}", "%Y%m%d")
    return e.ecrire(e.VIRTRN, valeurs)


def convertir_entrepot(donnees: bytes) -> bytes:
    taille = e.longueur(VIRTRN_04)
    if len(donnees) % taille:
        raise ValueError(f"VIRATT : {len(donnees)} octets, ni au format courant ni au format 0.4.x")
    morceaux = []
    for rang, debut in enumerate(range(0, len(donnees), taille), start=1):
        try:
            morceaux.append(_convertir(donnees[debut:debut + taille]))
        except ValueError as erreur:
            raise ValueError(f"VIRATT, virement {rang} : {erreur}") from erreur
    return b"".join(morceaux)


def reprendre(dossier: Path) -> str:
    """Convertit l'entrepôt de la génération courante. Rend le compte rendu."""
    with chaine.verrou(dossier):
        courant = dossier / chaine.generation_courante(dossier)
        try:
            e.octets_fichier(e.VIRTRN, courant / "VIRATT.dat")
            return f"entrepôt de {courant.name} vide ou déjà au format courant, rien à faire"
        except ValueError:
            pass  # pas au format courant : à convertir, ou à refuser
        fichiers = {nom: e.octets_fichier(dispo, courant / f"{nom}.dat")
                    for nom, dispo in chaine.PERMANENTS.items() if nom != "VIRATT"}
        fichiers["VIRATT"] = convertir_entrepot((courant / "VIRATT.dat").read_bytes())
        nouvelle = chaine.publier(dossier, fichiers)
        nombre = len(fichiers["VIRATT"]) // e.longueur(e.VIRTRN)
        return f"{nombre} virement(s) entreposé(s) converti(s), génération {nouvelle}"


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage : python -m virsepa.reprise <dossier de l'état>", file=sys.stderr)
        return 12
    try:
        print(f"VIRREPRI - {reprendre(Path(argv[0]))}")
    except (OSError, ValueError) as erreur:
        print(f"VIRREPRI - ERREUR : {erreur}", file=sys.stderr)
        return 12
    return 0


if __name__ == "__main__":
    sys.exit(main())
