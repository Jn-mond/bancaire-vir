"""Dispositions des enregistrements échangés avec le moteur COBOL.

Chaque disposition est définie une seule fois, ici. Les copybooks COBOL
(src/copy/VIRTRN.cpy, src/copy/VIRREJ.cpy) en sont générés par
`python -m virsepa.enregistrements`, et l'intégration continue vérifie
qu'ils sont à jour. Python et COBOL ne peuvent donc pas diverger.

Encodage des zones alphanumériques : un octet par caractère (Latin-1).
Un caractère absent de Latin-1 devient l'octet X'1A' (SUB), qui n'appartient
pas au jeu de caractères de l'EPC : le contrôle RG-12 le rejettera au lieu
de le laisser passer sous une forme altérée. Sur z/OS, la conversion en
EBCDIC se fait au transfert du fichier.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

SUB = 0x1A


@dataclass(frozen=True)
class Zone:
    nom: str
    longueur: int
    nature: str = "X"  # X alphanumérique, 9 numérique non signé, S signé (signe en tête séparé)
    decimales: int = 0
    commentaire: str = ""

    @property
    def pic(self) -> str:
        if self.nature == "X":
            return f"X({self.longueur})"
        signe = 1 if self.nature == "S" else 0
        entiers = self.longueur - self.decimales - signe
        pic = f"9({entiers})V9({self.decimales})" if self.decimales else f"9({entiers})"
        return ("S" + pic) if signe else pic


VIRTRN: tuple[Zone, ...] = (
    Zone("TRN-MSG-ID", 35, commentaire="GRPHDR/MSGID"),
    Zone("TRN-PMTINF-ID", 35, commentaire="PMTINF/PMTINFID"),
    Zone("TRN-SEQ", 7, "9", commentaire="RANG DE LA TRANSACTION DANS LE FICHIER"),
    Zone("TRN-PMT-MTD", 3, commentaire="PMTINF/PMTMTD"),
    Zone("TRN-SVC-LVL", 4, commentaire="PMTTPINF/SVCLVL/CD"),
    Zone("TRN-CHRG-BR", 4, commentaire="CHRGBR"),
    Zone("TRN-REQ-DATE", 8, "9", commentaire="REQDEXCTNDT/DT, AAAAMMJJ"),
    Zone("TRN-DBTR-NAME", 70, commentaire="DBTR/NM"),
    Zone("TRN-DBTR-ADR-TYP", 1, commentaire="S STRUCT., H HYBRIDE, U NON STRUCT."),
    Zone("TRN-DBTR-TOWN", 35, commentaire="DBTR/PSTLADR/TWNNM"),
    Zone("TRN-DBTR-CTRY", 2, commentaire="DBTR/PSTLADR/CTRY"),
    Zone("TRN-DBTR-IBAN", 34, commentaire="DBTRACCT/ID/IBAN"),
    Zone("TRN-DBTR-BIC", 11, commentaire="DBTRAGT/FININSTNID/BICFI"),
    Zone("TRN-E2E-ID", 35, commentaire="PMTID/ENDTOENDID"),
    Zone("TRN-CCY", 3, commentaire="INSTDAMT/@CCY"),
    Zone("TRN-AMOUNT", 11, "9", 2, commentaire="INSTDAMT"),
    Zone("TRN-CDTR-BIC", 11, commentaire="CDTRAGT/FININSTNID/BICFI"),
    Zone("TRN-CDTR-NAME", 70, commentaire="CDTR/NM"),
    Zone("TRN-CDTR-ADR-TYP", 1, commentaire="COMME TRN-DBTR-ADR-TYP"),
    Zone("TRN-CDTR-TOWN", 35, commentaire="CDTR/PSTLADR/TWNNM"),
    Zone("TRN-CDTR-CTRY", 2, commentaire="CDTR/PSTLADR/CTRY"),
    Zone("TRN-CDTR-IBAN", 34, commentaire="CDTRACCT/ID/IBAN"),
    Zone("TRN-RMT-USTRD", 140, commentaire="RMTINF/USTRD"),
    Zone("TRN-RMT-COUNT", 2, "9", commentaire="OCCURRENCES DE USTRD RECUES"),
    Zone("TRN-AMT-FLAG", 1, commentaire="D PLUS DE 2 DECIMALES, O DEPASSEMENT"),
    Zone("TRN-NOM-FLAG", 1, commentaire="D/C NOM DONNEUR/BENEF. > 70 CAR."),
    Zone("TRN-ORIGINE", 1, commentaire="R REMISE DU JOUR, E SORTIE D'ENTREPOT"),
    Zone("TRN-DATE-EXEC", 8, "9", commentaire="DATE D'EXECUTION RETENUE (VIRCTL)"),
    Zone("FILLER", 6),
)

VIRREJ: tuple[Zone, ...] = (
    Zone("REJ-MSG-ID", 35, commentaire="REMISE D'ORIGINE"),
    Zone("REJ-PMTINF-ID", 35, commentaire="LOT D'ORIGINE (NIVEAUX L ET T)"),
    Zone("REJ-SEQ", 7, "9", commentaire="RANG DE LA TRANSACTION (NIVEAU T)"),
    Zone("REJ-E2E-ID", 35, commentaire="ENDTOENDID (NIVEAU T)"),
    Zone("REJ-NIVEAU", 1, commentaire="F FICHIER, L LOT, T TRANSACTION"),
    Zone("REJ-CODE-ISO", 4, commentaire="CODE ISO 20022 DU MOTIF"),
    Zone("REJ-REGLE", 5, commentaire="REGLE DE GESTION, EX. RG-07"),
    Zone("REJ-MONTANT", 15, "9", 2, commentaire="MONTANT REJETE (TRONQUE AU CENTIME)"),
    Zone("REJ-NB-TX", 7, "9", commentaire="NOMBRE DE TRANSACTIONS REJETEES"),
    Zone("REJ-ORIGINE", 1, commentaire="R REMISE DU JOUR, E SORTIE D'ENTREPOT"),
    Zone("REJ-DBTR-IBAN", 34, commentaire="COMPTE DEBITE (REJETS T DU MOTEUR)"),
    Zone("FILLER", 11),
)


VIRCPT: tuple[Zone, ...] = (
    Zone("CPT-IBAN", 34, commentaire="CLE, FICHIER TRIE PAR IBAN CROISSANT"),
    Zone("CPT-STATUT", 1, commentaire="O OUVERT, C CLOS, B BLOQUE"),
    Zone("CPT-SOLDE", 16, "S", 2, commentaire="SOLDE EN EUROS"),
    Zone("CPT-DECOUVERT", 15, "9", 2, commentaire="DECOUVERT AUTORISE"),
    Zone("CPT-TITULAIRE", 70),
    Zone("FILLER", 14),
)

VIRHIS: tuple[Zone, ...] = (
    Zone("HIS-DATE-TRT", 8, "9", commentaire="DATE DU TRAITEMENT, AAAAMMJJ"),
    Zone("HIS-MSG-ID", 35),
    Zone("HIS-E2E-ID", 35),
    Zone("HIS-DBTR-IBAN", 34),
    Zone("HIS-CDTR-IBAN", 34),
    Zone("HIS-MONTANT", 11, "9", 2),
    Zone("HIS-SOLDE-AVANT", 16, "S", 2),
    Zone("HIS-SOLDE-APRES", 16, "S", 2),
    Zone("HIS-DATE-EXEC", 8, "9"),
    Zone("FILLER", 3),
)

VIRMSG: tuple[Zone, ...] = (
    Zone("MSG-ID", 35, commentaire="MSGID DE LA REMISE"),
    Zone("MSG-EMETTEUR", 34, commentaire="COMPTE DEBITE DU PREMIER LOT"),
    Zone("MSG-DATE", 8, "9", commentaire="DATE DE RECEPTION"),
    Zone("FILLER", 3),
)

VIRCAL: tuple[Zone, ...] = (
    Zone("CAL-DATE", 8, "9", commentaire="JOURS CONSECUTIFS, ORDRE CROISSANT"),
    Zone("CAL-OUVRE", 1, commentaire="O JOUR OUVRABLE, N SINON"),
    Zone("FILLER", 1),
)

VIRPRM: tuple[Zone, ...] = (
    Zone("PRM-DATE-TRT", 8, "9", commentaire="DATE DE TRAITEMENT"),
    Zone("PRM-FIN-ADR-NS", 8, "9", commentaire="FIN ADRESSES NON STRUCT., 0 SI NON FIXEE"),
    Zone("PRM-DUREE-MSG", 3, "9", commentaire="JOURS DE CONSERVATION DES MSGID (RG-02)"),
    Zone("PRM-DUREE-DOUBLON", 3, "9", commentaire="JOURS DE RECHERCHE DES DOUBLONS (RG-14)"),
    Zone("PRM-HORIZON", 3, "9", commentaire="JOURS MAXI D'ENTREPOSAGE (RG-16)"),
    Zone("FILLER", 55),
)

DISPOSITIONS = {"VIRTRN": VIRTRN, "VIRREJ": VIRREJ, "VIRCPT": VIRCPT, "VIRHIS": VIRHIS,
                "VIRMSG": VIRMSG, "VIRCAL": VIRCAL, "VIRPRM": VIRPRM}


def longueur(dispo: tuple[Zone, ...]) -> int:
    return sum(z.longueur for z in dispo)


def positions(dispo: tuple[Zone, ...]) -> dict[str, tuple[int, int]]:
    resultat, debut = {}, 1
    for z in dispo:
        resultat[z.nom] = (debut, debut + z.longueur - 1)
        debut += z.longueur
    return resultat


def _octets_texte(zone: Zone, texte: str) -> bytes:
    if len(texte) > zone.longueur:  # jamais de troncature en silence
        raise ValueError(f"{zone.nom} : {len(texte)} caractères ne tiennent pas en {zone.pic}")
    octets = bytes(ord(c) if ord(c) < 256 else SUB for c in texte)
    return octets.ljust(zone.longueur, b" ")


def ecrire(dispo: tuple[Zone, ...], valeurs: dict) -> bytes:
    """Construit un enregistrement fixe. Zone absente : espaces ou zéros."""
    morceaux = []
    for z in dispo:
        valeur = valeurs.get(z.nom)
        if z.nature == "X":
            morceaux.append(_octets_texte(z, valeur or ""))
        elif z.nature == "S":
            entier = int((Decimal(valeur or 0) * (10 ** z.decimales)).to_integral_value(ROUND_DOWN))
            chiffres = str(abs(entier))
            if len(chiffres) > z.longueur - 1:
                raise ValueError(f"{z.nom} : {valeur} ne tient pas en {z.pic}")
            signe = "-" if entier < 0 else "+"
            morceaux.append((signe + chiffres.zfill(z.longueur - 1)).encode("ascii"))
        else:
            entier = int((Decimal(valeur or 0) * (10 ** z.decimales)).to_integral_value(ROUND_DOWN))
            if entier < 0 or len(str(entier)) > z.longueur:
                raise ValueError(f"{z.nom} : {valeur} ne tient pas en {z.pic}")
            morceaux.append(str(entier).zfill(z.longueur).encode("ascii"))
    return b"".join(morceaux)


def octets_fichier(dispo: tuple[Zone, ...], chemin: Path) -> bytes:
    """Contenu d'un fichier. Absent ou coupé en plein enregistrement, c'est
    une erreur, jamais un fichier vide ou partiel."""
    donnees, taille = chemin.read_bytes(), longueur(dispo)
    if len(donnees) % taille:
        raise ValueError(f"{chemin} : {len(donnees)} octets, pas un multiple de {taille}")
    return donnees


def lire_fichier(dispo: tuple[Zone, ...], chemin: Path) -> list[dict]:
    donnees, taille = octets_fichier(dispo, chemin), longueur(dispo)
    return [lire(dispo, donnees[i:i + taille]) for i in range(0, len(donnees), taille)]


def lire(dispo: tuple[Zone, ...], octets: bytes) -> dict:
    if len(octets) != longueur(dispo):
        raise ValueError(f"{len(octets)} octets lus, {longueur(dispo)} attendus")
    valeurs, pos = {}, 0
    for z in dispo:
        brut = octets[pos:pos + z.longueur]
        pos += z.longueur
        if z.nom == "FILLER":
            continue
        if z.nature == "X":
            valeurs[z.nom] = brut.decode("latin-1").rstrip(" ")
        elif z.nature == "S":
            nombre = int(brut[1:]) * (-1 if brut[:1] == b"-" else 1)
            valeurs[z.nom] = Decimal(nombre).scaleb(-z.decimales)
        else:
            nombre = int(brut)
            valeurs[z.nom] = Decimal(nombre).scaleb(-z.decimales) if z.decimales else nombre
    return valeurs


def copybook(nom: str, dispo: tuple[Zone, ...]) -> str:
    """Texte du copybook COBOL de la disposition, colonnes 8 à 72."""
    lignes = [
        "      *" + "-" * 64,
        f"      * {nom} - ENREGISTREMENT DE {longueur(dispo)} OCTETS",
        "      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER",
        "      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7",
        "      *" + "-" * 64,
        f"       01  {nom}-ENR.",
    ]
    for (debut, fin), z in zip(positions(dispo).values(), dispo, strict=True):
        if z.commentaire:
            lignes.append(f"      *    {debut:03d}-{fin:03d} {z.commentaire}"[:72])
        if z.nature == "S":
            lignes.append(f"           05 {z.nom:<20} PIC {z.pic}")
            lignes.append("                                SIGN LEADING SEPARATE.")
        else:
            lignes.append(f"           05 {z.nom:<20} PIC {z.pic}.")
    for ligne in lignes:
        if len(ligne) > 72:
            raise ValueError(f"ligne au-delà de la colonne 72 : {ligne}")
    return "\n".join(lignes) + "\n"


if __name__ == "__main__":
    racine = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("src/copy")
    for nom, dispo in DISPOSITIONS.items():
        (racine / f"{nom}.cpy").write_text(copybook(nom, dispo))
        print(f"{nom}.cpy : {longueur(dispo)} octets")
