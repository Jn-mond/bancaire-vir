"""Calendrier des jours ouvrables (fichier VIRCAL).

La banque fictive retient les jours d'ouverture de T2 (anciennement TARGET),
comme le rulebook SCT pour les échanges entre banques (R1, chapitre 7).
Calendrier fixé par la BCE (communiqué du 14/12/2000, en vigueur depuis
2002) : T2 est fermé le samedi, le dimanche, le 1er janvier, le Vendredi
saint, le lundi de Pâques, le 1er mai, le 25 et le 26 décembre.

Usage :
    python -m virsepa.calendrier 2026 2028 VIRCAL.dat
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path

from virsepa import enregistrements as e


def paques(annee: int) -> date:
    """Dimanche de Pâques (calendrier grégorien, algorithme dit de Meeus)."""
    a, b, c = annee % 19, annee // 100, annee % 100
    d, ee = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    m = (32 + 2 * ee + 2 * i - h - k) % 7
    n = (a + 11 * h + 22 * m) // 451
    mois = (h + m - 7 * n + 114) // 31
    jour = (h + m - 7 * n + 114) % 31 + 1
    return date(annee, mois, jour)


def fermetures_t2(annee: int) -> set[date]:
    p = paques(annee)
    return {date(annee, 1, 1), p - timedelta(days=2), p + timedelta(days=1),
            date(annee, 5, 1), date(annee, 12, 25), date(annee, 12, 26)}


def est_ouvrable(jour: date) -> bool:
    return jour.weekday() < 5 and jour not in fermetures_t2(jour.year)


def enregistrements(debut: date, fin: date) -> bytes:
    """Un enregistrement VIRCAL par jour, de debut à fin inclus."""
    sortie, jour = [], debut
    while jour <= fin:
        sortie.append(e.ecrire(e.VIRCAL, {"CAL-DATE": int(jour.strftime("%Y%m%d")),
                                          "CAL-OUVRE": "O" if est_ouvrable(jour) else "N"}))
        jour += timedelta(days=1)
    return b"".join(sortie)


if __name__ == "__main__":
    premiere, derniere, chemin = int(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
    chemin.write_bytes(enregistrements(date(premiere, 1, 1), date(derniere, 12, 31)))
    print(f"{chemin} : calendrier {premiere}-{derniere}")
