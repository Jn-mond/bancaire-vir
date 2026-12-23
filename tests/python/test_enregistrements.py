"""Dispositions des enregistrements VIRTRN et VIRREJ.

La disposition est définie une seule fois, en Python
(src/python/virsepa/enregistrements.py). Les copybooks COBOL en sont
générés : ces tests vérifient les positions publiées dans le dossier de
spécifications (section 7) et l'égalité avec les copybooks versionnés.
"""

from decimal import Decimal

import pytest

from conftest import RACINE
from virsepa import enregistrements as e

POSITIONS_DOSSIER = {
    "TRN-MSG-ID": (1, 35), "TRN-PMTINF-ID": (36, 70), "TRN-SEQ": (71, 77),
    "TRN-PMT-MTD": (78, 80), "TRN-SVC-LVL": (81, 84), "TRN-CHRG-BR": (85, 88),
    "TRN-REQ-DATE": (89, 96), "TRN-DBTR-NAME": (97, 166), "TRN-DBTR-ADR-TYP": (167, 167),
    "TRN-DBTR-TOWN": (168, 202), "TRN-DBTR-CTRY": (203, 204), "TRN-DBTR-IBAN": (205, 238),
    "TRN-DBTR-BIC": (239, 249), "TRN-E2E-ID": (250, 284), "TRN-CCY": (285, 287),
    "TRN-AMOUNT": (288, 298), "TRN-CDTR-BIC": (299, 309), "TRN-CDTR-NAME": (310, 379),
    "TRN-CDTR-ADR-TYP": (380, 380), "TRN-CDTR-TOWN": (381, 415), "TRN-CDTR-CTRY": (416, 417),
    "TRN-CDTR-IBAN": (418, 451), "TRN-RMT-USTRD": (452, 591), "TRN-RMT-COUNT": (592, 593),
    "TRN-AMT-FLAG": (594, 594), "TRN-NOM-FLAG": (595, 595), "TRN-ORIGINE": (596, 596),
    "TRN-DATE-EXEC": (597, 604), "TRN-FORMAT": (605, 608),
    "TRN-DBTR-DEPT": (609, 678), "TRN-DBTR-SUB-DEPT": (679, 748), "TRN-DBTR-STREET": (749, 818),
    "TRN-DBTR-BLDG-NB": (819, 834), "TRN-DBTR-BLDG-NAME": (835, 869), "TRN-DBTR-FLOOR": (870, 939),
    "TRN-DBTR-PO-BOX": (940, 955), "TRN-DBTR-ROOM": (956, 1025), "TRN-DBTR-POST-CD": (1026, 1041),
    "TRN-DBTR-TOWN-LOC": (1042, 1076), "TRN-DBTR-DISTRICT": (1077, 1111),
    "TRN-DBTR-CTRY-SUB": (1112, 1146), "TRN-DBTR-ADR-LINE-1": (1147, 1216),
    "TRN-DBTR-ADR-LINE-2": (1217, 1286), "TRN-CDTR-DEPT": (1287, 1356),
    "TRN-CDTR-ADR-LINE-2": (1895, 1964), "TRN-MSG-ID-BORDS": (1965, 1968),
    "TRN-PMTINF-ID-BORDS": (1969, 1972), "TRN-E2E-ID-BORDS": (1973, 1976), "FILLER": (1977, 2000),
}


@pytest.mark.technique("format des enregistrements")
def test_virtrn_fait_2000_octets_aux_positions_du_dossier():
    assert e.longueur(e.VIRTRN) == 2000
    positions = e.positions(e.VIRTRN)
    for nom, attendu in POSITIONS_DOSSIER.items():
        assert positions[nom] == attendu, nom


@pytest.mark.technique("format des enregistrements")
def test_longueurs_des_autres_fichiers_conformes_au_dossier():
    longueurs = {nom: e.longueur(d) for nom, d in e.DISPOSITIONS.items()}
    assert longueurs == {"VIRTRN": 2000, "VIRREJ": 200, "VIRCPT": 150, "VIRHIS": 200,
                         "VIRMSG": 80, "VIRRCU": 100, "VIRCAL": 10, "VIRPRM": 80}


@pytest.mark.technique("format des enregistrements")
def test_zone_signee_en_tete_separee():
    octets = e.ecrire(e.VIRCPT, {"CPT-SOLDE": Decimal("-1250.50")})
    assert octets[35:51] == b"-000000000125050"
    assert e.lire(e.VIRCPT, octets)["CPT-SOLDE"] == Decimal("-1250.50")


@pytest.mark.technique("format des enregistrements")
def test_ecriture_puis_lecture_restitue_les_valeurs():
    valeurs = {"TRN-MSG-ID": "VIR-2026-12-000001", "TRN-SEQ": 42,
               "TRN-AMOUNT": Decimal("1250.50"), "TRN-CDTR-NAME": "SARL LES ATELIERS DU CANAL"}
    octets = e.ecrire(e.VIRTRN, valeurs)
    assert len(octets) == 2000
    relu = e.lire(e.VIRTRN, octets)
    assert relu["TRN-MSG-ID"] == "VIR-2026-12-000001"
    assert relu["TRN-SEQ"] == 42
    assert relu["TRN-AMOUNT"] == Decimal("1250.50")
    assert relu["TRN-CDTR-NAME"] == "SARL LES ATELIERS DU CANAL"
    assert octets[287:298] == b"00000125050"


@pytest.mark.regle("RG-12")
def test_caractere_hors_latin1_remplace_par_un_octet_hors_jeu_epc():
    octets = e.ecrire(e.VIRTRN, {"TRN-CDTR-NAME": "Café Žižek"})
    nom = octets[309:379]
    assert nom.startswith(b"Caf\xe9 \x1ai\x1aek")


@pytest.mark.technique("format des enregistrements")
def test_copybooks_versionnes_egaux_a_la_generation():
    for nom, dispo in e.DISPOSITIONS.items():
        versionne = (RACINE / f"src/copy/CP{nom}.cpy").read_text()
        assert versionne == e.copybook(nom, dispo), nom
