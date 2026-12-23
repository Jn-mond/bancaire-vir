"""Zéro erreur : aucun incident ne doit passer inaperçu ni fausser un montant.

Chaque test reproduit un défaut constaté dans la version 0.4.0 : fichier
abîmé, disque plein, programme planté, remise piégée, jour de traitement
manqué. La règle est la même partout : soit la chaîne donne le résultat
juste, soit elle s'arrête en code retour 12 ou 16 sans toucher aux soldes.
"""

from __future__ import annotations

import fcntl
import os
import re
import resource
import signal
import subprocess
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from lxml import etree

from conftest import RACINE
from jeu_essai import IBAN_DONNEUR, XSD, J, lancer, motifs, remise, solde, tx
from virsepa import annuaire, chaine, sorties
from virsepa import enregistrements as e
from virsepa.chaine import generation_courante, initialiser
from virsepa.remise import convertir

BUILD = RACINE / "build"
SAMEDI, LUNDI, MARDI = date(2026, 12, 5), date(2026, 12, 7), date(2026, 12, 8)
P2 = {"p": "urn:iso:std:iso:20022:tech:xsd:pain.002.001.10"}
P8 = {"p": "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"}


def deux_virements() -> bytes:
    return remise(tx("E2E-0001", "100.00"), tx("E2E-0002", "50.00"))


def remplacer(xml: bytes, ancien: str, nouveau: str) -> bytes:
    assert ancien.encode() in xml
    return xml.replace(ancien.encode(), nouveau.encode())


def rien_n_a_bouge(etat) -> bool:
    return generation_courante(etat) == "G0001" and solde(etat) == Decimal("10000.00")


# --- Programmes COBOL face à un fichier abîmé ou à un disque plein -------------

W, G = "travail", "generation"
FICHIERS = {
    "PGVIRCTL": {"VIRPRM": W, "VIRCAL": G, "VIRMSG": G, "VIRRCU": W, "VIRHIS": G, "VIRTRN": W,
               "VIRVAL": W, "VIRATT": W, "VIRREJC": W, "VIRMSGN": W},
    "PGVIRIMP": {"VIRPRM": W, "VIRCPT": G, "VIRVAL": W,
               "VIRCPTN": W, "VIRHISJ": W, "VIREMI": W, "VIRREJI": W},
    "PGVIRBCL": {"VIRRCU": W, "VIRREJA": W, "VIRATTV": G,
               "VIRTRN": W, "VIREMI": W, "VIRATT": W, "VIRREJC": W, "VIRREJI": W,
               "VIRCPT": G, "VIRCPTN": W, "VIRHISJ": W, "VIRHIS": G, "VIRHISN": W, "VIRHISA": W},
    "PGVIRPUR": {"VIRPRM": W, "VIRHIS": G, "VIRHISJ": W, "VIRHISN": W, "VIRHISA": W},
}


@pytest.fixture
def poste(etat, tmp_path):
    """Une journée arrêtée avant le bouclage : tous les fichiers existent.
    Le compte débité a déjà un historique et une remise reçue (G0002)."""
    lancer(etat, tmp_path, remise(tx("HIER", "1.00"), msg_id="M-HIER"), nom="hier")
    lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00"), tx("E2E-0002", "50.00"),
                                  tx("E2E-0003", "7.00", devise="USD"),
                                  tx("E2E-0004", "50000.00")),
           nom="jour", arret_avant="STEP050")
    lieux = {W: tmp_path / "jour", G: etat / generation_courante(etat)}

    def chemin(programme: str, dd: str) -> Path:
        nom = "VIRATT" if dd == "VIRATTV" else dd  # VIRATTV : l'entrepôt de la veille
        return lieux[FICHIERS[programme][dd]] / f"{nom}.dat"

    def lancer_programme(programme: str, taille_maxi: int | None = None):
        env = dict(os.environ, COB_LIBRARY_PATH=str(BUILD))
        env |= {f"DD_{dd}": str(chemin(programme, dd)) for dd in FICHIERS[programme]}

        def disque_plein():
            # Au-delà de taille_maxi octets, l'écriture échoue comme sur un disque plein.
            if taille_maxi is not None:
                signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
                resource.setrlimit(resource.RLIMIT_FSIZE, (taille_maxi, taille_maxi))

        r = subprocess.run([str(BUILD / programme)], env=env, capture_output=True, text=True,
                           preexec_fn=disque_plein)
        return r.returncode, r.stdout + r.stderr

    return chemin, lancer_programme


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("programme", list(FICHIERS))
def test_poste_sain(poste, programme):
    """Témoin : sans incident, les mêmes fichiers passent."""
    _, lancer_programme = poste
    code, journal = lancer_programme(programme)
    assert code == (4 if programme in ("PGVIRCTL", "PGVIRIMP") else 0), journal


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("programme, dd", [
    ("PGVIRCTL", "VIRPRM"), ("PGVIRCTL", "VIRCAL"), ("PGVIRCTL", "VIRMSG"), ("PGVIRCTL", "VIRHIS"),
    ("PGVIRCTL", "VIRRCU"),
    ("PGVIRCTL", "VIRTRN"), ("PGVIRIMP", "VIRPRM"), ("PGVIRIMP", "VIRCPT"), ("PGVIRIMP", "VIRVAL"),
    ("PGVIRBCL", "VIRRCU"),
    ("PGVIRBCL", "VIRTRN"), ("PGVIRBCL", "VIREMI"), ("PGVIRBCL", "VIRREJC"), ("PGVIRBCL", "VIRREJI"),
    ("PGVIRBCL", "VIRCPT"), ("PGVIRBCL", "VIRCPTN"), ("PGVIRBCL", "VIRHISJ"),
    ("PGVIRBCL", "VIRHIS"), ("PGVIRBCL", "VIRHISN"),
    ("PGVIRPUR", "VIRPRM"), ("PGVIRPUR", "VIRHIS"), ("PGVIRPUR", "VIRHISJ"),
])
def test_fichier_coupe_en_plein_enregistrement(poste, programme, dd):
    chemin, lancer_programme = poste
    fichier = chemin(programme, dd)
    fichier.write_bytes(fichier.read_bytes()[:-5])
    code, journal = lancer_programme(programme)
    assert code == 12, journal
    assert dd in journal


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("dd", ["VIRREJA", "VIRATTV", "VIRATT"])
def test_debut_d_enregistrement_seul_refuse(poste, dd):
    """Ces fichiers sont vides ce jour-là : un reste d'écriture n'est pas un vide."""
    chemin, lancer_programme = poste
    assert chemin("PGVIRBCL", dd).read_bytes() == b""
    chemin("PGVIRBCL", dd).write_bytes(b"X" * 50)
    code, journal = lancer_programme("PGVIRBCL")
    assert code == 12 and dd in journal, journal


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("programme, taille_maxi, dd", [
    ("PGVIRCTL", 700, "VIRVAL"), ("PGVIRCTL", 100, "VIRVAL"),
    ("PGVIRIMP", 300, "VIREMI"), ("PGVIRIMP", 100, "VIRHISJ"),
    ("PGVIRPUR", 100, "VIRHISN"), ("PGVIRPUR", 300, "VIRHISN"),
])
def test_disque_plein(poste, programme, taille_maxi, dd):
    _, lancer_programme = poste
    code, journal = lancer_programme(programme, taille_maxi)
    assert code == 12, journal
    assert dd in journal


@pytest.mark.regle("RG-21")
def test_virtrn_d_un_autre_format(poste):
    """PGVIRCTL refuse lui-même un enregistrement sans la marque de format : lu
    de travers, un virement partirait avec les données d'un autre."""
    chemin, lancer_programme = poste
    virtrn, taille = chemin("PGVIRCTL", "VIRTRN"), e.longueur(e.VIRTRN)
    octets = virtrn.read_bytes()
    virtrn.write_bytes(octets[:taille + 604] + b"    " + octets[taille + 608:])
    code, journal = lancer_programme("PGVIRCTL")
    assert code == 12 and "VIRTRN" in journal, journal


@pytest.mark.regle("RG-02")
@pytest.mark.parametrize("fois", [0, 2])
def test_une_seule_remise_du_jour(poste, fois):
    chemin, lancer_programme = poste
    fichier = chemin("PGVIRCTL", "VIRRCU")
    fichier.write_bytes(fichier.read_bytes() * fois)
    code, journal = lancer_programme("PGVIRCTL")
    assert code == 12 and "VIRRCU" in journal, journal


@pytest.mark.regle("RG-20")
def test_disque_plein_sur_les_rejets_puis_la_liste_des_remises(poste):
    """Aucun virement accepté : les premières écritures sont un rejet, puis VIRMSGN."""
    chemin, lancer_programme = poste
    virtrn = chemin("PGVIRCTL", "VIRTRN")
    taille = e.longueur(e.VIRTRN)
    usd = virtrn.read_bytes()[2 * taille:3 * taille]
    virtrn.write_bytes(usd)
    code, journal = lancer_programme("PGVIRCTL", 100)
    assert code == 12 and "VIRREJC" in journal, journal
    virtrn.write_bytes(b"")
    code, journal = lancer_programme("PGVIRCTL", 40)
    assert code == 12 and "VIRMSGN" in journal, journal


@pytest.mark.regle("RG-20")
def test_disque_plein_sur_l_archive(poste):
    chemin, lancer_programme = poste
    virhis = chemin("PGVIRPUR", "VIRHIS")
    virhis.write_bytes(b"20260101" + virhis.read_bytes()[8:])
    code, journal = lancer_programme("PGVIRPUR", 100)
    assert code == 12 and "VIRHISA" in journal, journal


@pytest.mark.regle("RG-20")
def test_disque_plein_sur_les_comptes(poste):
    chemin, lancer_programme = poste
    chemin("PGVIRIMP", "VIRVAL").write_bytes(b"")
    code, journal = lancer_programme("PGVIRIMP", 300)
    assert code == 12 and "VIRCPTN" in journal, journal


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("programme, dd, position, octets", [
    ("PGVIRCTL", "VIRPRM", 0, b"20261399"),      # date de traitement impossible
    ("PGVIRCTL", "VIRPRM", 16, b"   "),          # durée de conservation à blanc
    ("PGVIRCTL", "VIRCAL", 0, b"ABCDEFGH"),
    ("PGVIRCTL", "VIRCAL", 8, b"?"),             # ni ouvrable ni fermé
    ("PGVIRCTL", "VIRMSG", 69, b"00000000"),
    ("PGVIRCTL", "VIRRCU", 0, b"AUTRE"),         # remise du jour absente de VIRRCU
    ("PGVIRCTL", "VIRRCU", 35, b" " * 34),       # émetteur à blanc
    ("PGVIRCTL", "VIRHIS", 0, b"20260231"),
    ("PGVIRCTL", "VIRTRN", 595, b"?"),           # origine inconnue : RG-14 serait sautée
    ("PGVIRCTL", "VIRTRN", 88, b"20261399"),     # date demandée impossible, après le jour traité
    ("PGVIRCTL", "VIRTRN", 88, b"20260231"),     # date demandée impossible, avant le jour traité
    ("PGVIRCTL", "VIRTRN", 88, b"        "),
    ("PGVIRIMP", "VIRPRM", 0, b"        "),
    ("PGVIRIMP", "VIRCPT", 36, b"ABC"),          # solde illisible
    ("PGVIRIMP", "VIRCPT", 34, b"?"),            # statut inconnu
    ("PGVIRIMP", "VIRVAL", 287, b"ABC"),         # montant illisible
    ("PGVIRBCL", "VIRRCU", 73, b"ABC"),          # nombre reçu illisible
    ("PGVIRBCL", "VIRRCU", 80, b"   "),          # total reçu à blanc
    ("PGVIRPUR", "VIRPRM", 0, b"20261399"),
    ("PGVIRPUR", "VIRPRM", 19, b"   "),          # durée de recherche à blanc
    ("PGVIRPUR", "VIRHIS", 0, b"20260231"),
    ("PGVIRPUR", "VIRHIS", 0, b"        "),
])
def test_donnee_corrompue_arrete_le_programme(poste, programme, dd, position, octets):
    chemin, lancer_programme = poste
    fichier = chemin(programme, dd)
    contenu = bytearray(fichier.read_bytes())
    contenu[position:position + len(octets)] = octets
    fichier.write_bytes(contenu)
    code, journal = lancer_programme(programme)
    assert code == 12, journal
    assert f"{programme} - " in journal and dd in journal, journal


# --- Bouclage étendu aux comptes et à l'historique (RG-20) -----------------------

def modifier(fichier: Path, dispo, rang: int, **zones) -> None:
    taille, octets = e.longueur(dispo), fichier.read_bytes()
    lignes = [e.lire(dispo, octets[i:i + taille]) for i in range(0, len(octets), taille)]
    lignes[rang] |= {cle.replace("_", "-"): valeur for cle, valeur in zones.items()}
    fichier.write_bytes(b"".join(e.ecrire(dispo, ligne) for ligne in lignes))


def retirer_dernier(fichier: Path, dispo) -> None:
    fichier.write_bytes(fichier.read_bytes()[:-e.longueur(dispo)])


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("abimer", [
    lambda c: retirer_dernier(c("PGVIRBCL", "VIRCPTN"), e.VIRCPT),
    lambda c: modifier(c("PGVIRBCL", "VIRCPTN"), e.VIRCPT, 0, CPT_SOLDE=Decimal("9848.99")),
    lambda c: modifier(c("PGVIRBCL", "VIRCPTN"), e.VIRCPT, 1, CPT_IBAN="FR0000000000000000000000000"),
    lambda c: retirer_dernier(c("PGVIRBCL", "VIRHISJ"), e.VIRHIS),
    lambda c: modifier(c("PGVIRBCL", "VIRHISJ"), e.VIRHIS, 0, HIS_MONTANT=Decimal("99.99")),
], ids=["compte perdu", "solde faux d'un centime", "compte remplacé", "historique incomplet",
        "historique faux d'un centime"])
def test_bouclage_des_comptes_et_de_l_historique(poste, abimer):
    chemin, lancer_programme = poste
    abimer(chemin)
    code, journal = lancer_programme("PGVIRBCL")
    assert code == 16, journal
    assert "BOUCLAGE;KO" in journal


def deplacer_vers_l_archive(c) -> None:
    """Le premier virement gardé passe dans l'archive, modifié d'un octet."""
    garde = c("PGVIRBCL", "VIRHISN")
    octets = garde.read_bytes()
    taille = e.longueur(e.VIRHIS)
    garde.write_bytes(octets[taille:])
    c("PGVIRBCL", "VIRHISA").write_bytes(octets[:taille - 1] + b"X")


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("abimer, message", [
    (lambda c: retirer_dernier(c("PGVIRBCL", "VIRHISN"), e.VIRHIS), "PERDU"),
    (lambda c: modifier(c("PGVIRBCL", "VIRHISN"), e.VIRHIS, 0, HIS_MONTANT=Decimal("0.99")), "PERDU"),
    (lambda c: modifier(c("PGVIRBCL", "VIRHISN"), e.VIRHIS, 0, HIS_E2E_ID="AUTRE"), "PERDU"),
    (deplacer_vers_l_archive, "PERDU"),
    (lambda c: c("PGVIRBCL", "VIRHISN").write_bytes(c("PGVIRBCL", "VIRHISN").read_bytes()
                                                  + c("PGVIRBCL", "VIRHISJ").read_bytes()), "AJOUTE"),
    (lambda c: c("PGVIRBCL", "VIRHISA").write_bytes(c("PGVIRBCL", "VIRHISJ").read_bytes()), "AJOUTE"),
], ids=["virement perdu", "montant changé", "référence changée", "archive altérée",
        "virement en trop", "archive en trop"])
def test_bouclage_de_la_purge(poste, abimer, message):
    chemin, lancer_programme = poste
    abimer(chemin)
    code, journal = lancer_programme("PGVIRBCL")
    assert code == 16 and f"{message} PAR LA PURGE" in journal, journal


# --- Orchestrateur ----------------------------------------------------------------

def remplacer_programme(monkeypatch, tmp_path, nom: str, corps: str) -> None:
    faux = tmp_path / "build"
    faux.mkdir()
    for fichier in BUILD.iterdir():
        if fichier.is_file() and fichier.name != nom:
            (faux / fichier.name).symlink_to(fichier)
    if corps:
        (faux / nom).write_text(f"#!/bin/sh\n{corps}\n")
        (faux / nom).chmod(0o755)
    monkeypatch.setattr(chaine, "BUILD", faux)


@pytest.mark.regle("RG-20", "RG-21")
@pytest.mark.parametrize("programme", list(FICHIERS))
@pytest.mark.parametrize("corps", ["exit 1", "kill -SEGV $$", ""], ids=["rc 1", "signal", "absent"])
def test_programme_plante_n_est_jamais_un_succes(etat, tmp_path, monkeypatch, programme, corps):
    """Le moteur COBOL rend 1 sur une erreur d'exécution et un signal donne un
    code négatif : aucun des deux ne vaut « 4 ou moins »."""
    remplacer_programme(monkeypatch, tmp_path, programme, corps)
    cr = lancer(etat, tmp_path, deux_virements())
    assert cr.code_retour == 12 and cr.generation is None
    assert rien_n_a_bouge(etat)


@pytest.mark.regle("RG-21")
def test_generation_orpheline_apres_une_coupure(etat, tmp_path):
    """Coupure entre le renommage de G0002 et la bascule de COURANT."""
    (etat / "G0002").mkdir()
    (etat / "G0002" / "VIRCPT.dat").write_bytes(b"reste d'un passage interrompu")
    cr = lancer(etat, tmp_path, deux_virements())
    assert cr.code_retour == 0 and cr.generation == "G0002"
    assert solde(etat) == Decimal("9850.00")


@pytest.mark.regle("RG-21")
def test_deux_chaines_en_meme_temps(etat, tmp_path):
    with open(etat / "VERROU", "w") as verrou:
        fcntl.flock(verrou, fcntl.LOCK_EX)
        cr = lancer(etat, tmp_path, deux_virements())
        assert cr.code_retour == 12 and rien_n_a_bouge(etat)
    assert lancer(etat, tmp_path, deux_virements(), nom="apres").code_retour == 0


@pytest.mark.regle("RG-21")
@pytest.mark.parametrize("nom", ["VIRCPT", "VIRHIS", "VIRMSG", "VIRATT", "VIRCAL", "VIRPRM"])
@pytest.mark.parametrize("abimer", [lambda f: f.write_bytes(f.read_bytes() + b"xxxxx"),
                                    lambda f: f.unlink()], ids=["taille fausse", "absent"])
def test_fichier_permanent_abime(etat, tmp_path, nom, abimer):
    abimer(etat / "G0001" / f"{nom}.dat")
    cr = lancer(etat, tmp_path, deux_virements())
    assert cr.code_retour == 12 and cr.generation is None
    assert generation_courante(etat) == "G0001"


# --- Doublons et dates ----------------------------------------------------------------

@pytest.mark.regle("RG-14", "RG-16")
def test_doublon_d_un_virement_entrepose(etat, tmp_path):
    """Le même virement renvoyé sous une autre remise pendant que le premier
    attend son échéance : sans contrôle, le client serait débité deux fois."""
    lancer(etat, tmp_path, remise(tx("FAC-1", "100.00"), date_execution=SAMEDI))
    cr = lancer(etat, tmp_path, remise(tx("FAC-1", "100.00"), msg_id="AUTRE", date_execution=SAMEDI),
                jour=date(2026, 12, 3), nom="run2")
    assert motifs(cr) == [("T", "AM05", "RG-14")]
    cr = lancer(etat, tmp_path, None, jour=LUNDI, nom="run3")
    assert len(cr.emis) == 1 and cr.rejets == []
    assert solde(etat) == Decimal("9900.00")


@pytest.mark.regle("RG-18", "RG-16")
def test_jour_de_traitement_manque(etat, tmp_path):
    """Échéance lundi, chaîne passée mardi seulement : le compte est débité,
    donc le virement part, et le retard est signalé (code retour 4)."""
    lancer(etat, tmp_path, remise(tx("FAC-1", "100.00"), date_execution=SAMEDI))
    cr = lancer(etat, tmp_path, None, jour=MARDI, nom="run2")
    assert cr.etapes["STEP070"] == 4 and solde(etat) == Decimal("9900.00")
    document = etree.parse(str(cr.pacs008))
    assert document.findtext(".//p:IntrBkSttlmDt", namespaces=P8) == "2026-12-08"
    assert any("RETARD" in ligne and "FAC-1" in ligne for ligne in cr.journal)


# --- Remises piégées ou inhabituelles ----------------------------------------------------

@pytest.mark.regle("RG-01")
def test_commentaire_xml_dans_un_montant(etat, tmp_path):
    """100.00 coupé par un commentaire était lu 1 : débit de 1 euro au lieu de 100."""
    xml = remplacer(remise(tx("E2E-0001", "100.00")), "100.00", "1<!-- x -->00<?y z?>.00")
    cr = lancer(etat, tmp_path, xml)
    assert cr.code_retour == 0 and solde(etat) == Decimal("9900.00")


@pytest.mark.regle("RG-01")
def test_entite_xml_refusee():
    xml = remise(tx("E2E-0001", "100.00"))
    declaration, corps = xml.split(b"?>", 1)
    piege = declaration + b'?><!DOCTYPE Document [<!ENTITY z "00">]>' + corps.replace(b"100.00", b"1&z;.00")
    conversion = convertir(piege, XSD)
    assert [(r.niveau, r.code, r.regle) for r in conversion.rejets] == [("F", "FF01", "RG-01")]
    assert conversion.transactions == []


@pytest.mark.regle("RG-16")
@pytest.mark.parametrize("texte", ["2026-12-02+01:00", "2026-12-02Z"])
def test_date_avec_fuseau_horaire(etat, tmp_path, texte):
    cr = lancer(etat, tmp_path, remplacer(deux_virements(), "<Dt>2026-12-02</Dt>", f"<Dt>{texte}</Dt>"))
    assert cr.code_retour == 0 and len(cr.emis) == 2


@pytest.mark.regle("RG-16")
@pytest.mark.parametrize("annee", ["12026", "-2026"])
def test_annee_hors_des_quatre_chiffres(etat, tmp_path, annee):
    cr = lancer(etat, tmp_path, remplacer(deux_virements(), "<Dt>2026-12-02", f"<Dt>{annee}-12-02"))
    assert motifs(cr) == [("T", "DT01", "RG-16")] * 2


@pytest.mark.regle("RG-19", "RG-12")
@pytest.mark.parametrize("ancien, nouveau, nb_emis", [
    ("E2E-0002", "E2E-€2", 1), ("VIR-2026-12-02-0001", "VIR-€", 0), ("LOT-01", "LOT-€", 0),
    ("E2E-0002", "   ", 1), ("LOT-01", "   ", 2)])
def test_identifiant_illisible_n_arrete_pas_l_emission(etat, tmp_path, ancien, nouveau, nb_emis):
    """Un seul identifiant hors du jeu de caractères arrêtait STEP070 : les
    autres virements, déjà débités, ne partaient pas."""
    cr = lancer(etat, tmp_path, remplacer(deux_virements(), ancien, nouveau))
    assert cr.code_retour in (0, 4) and "STEP070" in cr.etapes
    assert len(cr.emis) == nb_emis and (cr.pacs008 is not None) == (nb_emis > 0)
    assert len(cr.pain002) == (1 if cr.rejets else 0)


@pytest.mark.regle("RG-19", "RG-01")
def test_msgid_d_un_fichier_non_conforme(etat, tmp_path):
    xml = remplacer(deux_virements(), "VIR-2026-12-02-0001", "R&amp;D/€")
    cr = lancer(etat, tmp_path, remplacer(xml, "<PmtMtd>TRF", "<PmtMtd>XXX"))
    [chemin] = cr.pain002
    assert etree.parse(str(chemin)).findtext(".//p:OrgnlMsgId", namespaces=P2) == "R&D/?"


@pytest.mark.regle("RG-22", "RG-07")
def test_iban_en_minuscules_juge_comme_par_le_moteur():
    """Le registre admet des minuscules dans un segment 11!c, et SPVIRIBA aussi :
    l'annuaire doit juger de même, sinon RG-22 est sautée avant le débit."""
    assert annuaire.iban_bien_forme(IBAN_DONNEUR.lower().replace("fr", "FR", 1))


@pytest.mark.regle("RG-01")
def test_texte_trop_long_jamais_tronque_en_silence():
    with pytest.raises(ValueError, match="TRN-E2E-ID"):
        e.ecrire(e.VIRTRN, {"TRN-E2E-ID": "X" * 36})


# --- Émission des messages (STEP070) ----------------------------------------------------

@pytest.mark.regle("RG-18", "RG-19")
def test_identifiants_uniques_pour_deux_passages_le_meme_jour(etat, tmp_path):
    ids = []
    for n in (1, 2):
        cr = lancer(etat, tmp_path, remise(tx(f"E{n}", "1.00"), tx(f"U{n}", "1.00", devise="USD"),
                                           msg_id=f"M{n}"), nom=f"run{n}")
        pacs, [pain] = etree.parse(str(cr.pacs008)), map(etree.parse, map(str, cr.pain002))
        ids += [pacs.findtext(".//p:GrpHdr/p:MsgId", namespaces=P8), pacs.findtext(".//p:TxId", namespaces=P8),
                pain.findtext(".//p:GrpHdr/p:MsgId", namespaces=P2), pain.findtext(".//p:StsId", namespaces=P2)]
    assert len(set(ids)) == 8, ids


@pytest.mark.regle("RG-18", "RG-21")
@pytest.mark.parametrize("nom", ["VIREMI", "VIRREJ"])
@pytest.mark.parametrize("abimer", [lambda f: f.unlink(), lambda f: f.write_bytes(f.read_bytes()[:-1] + b"")],
                         ids=["absent", "coupé"])
def test_generation_incomplete_a_l_emission(etat, tmp_path, nom, abimer):
    lancer(etat, tmp_path, remise(tx("E1", "1.00"), tx("U1", "1.00", devise="USD")))
    abimer(etat / "G0002" / f"{nom}.dat")
    emission = sorties.emettre(etat / "G0002", J, tmp_path / "relance")
    assert emission.code_retour == 12 and nom in emission.message
    assert not (tmp_path / "relance").exists()


@pytest.mark.regle("RG-18", "RG-21")
def test_panne_d_ecriture_ne_laisse_aucun_message_partiel(etat, tmp_path, monkeypatch):
    lancer(etat, tmp_path, remise(tx("E1", "1.00"), tx("U1", "1.00", devise="USD")))
    ecrire_vraiment, sortie = Path.write_bytes, tmp_path / "relance"

    def disque_plein(chemin, octets):
        if "pain002" in chemin.name:
            raise OSError(28, "No space left on device")
        return ecrire_vraiment(chemin, octets)

    monkeypatch.setattr(Path, "write_bytes", disque_plein)
    assert sorties.emettre(etat / "G0002", J, sortie).code_retour == 12
    assert list(sortie.iterdir()) == []
    monkeypatch.undo()
    assert sorties.emettre(etat / "G0002", J, sortie).code_retour == 0
    assert len(list(sortie.iterdir())) == 2


@pytest.mark.regle("RG-19", "RG-21")
def test_relance_sans_message_perime(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("E1", "1.00"), tx("U1", "1.00", devise="USD")))
    sortie = tmp_path / "relance"
    emission = sorties.emettre(etat / "G0002", J, sortie)
    perime = sortie / emission.pain002[0].name.replace("0001.xml", "0002.xml")
    perime.write_text("reste d'un essai")
    sorties.emettre(etat / "G0002", J, sortie)
    assert sorted(sortie.iterdir()) == sorted([emission.pacs008, *emission.pain002])


@pytest.mark.regle("RG-19", "RG-02", "RG-22")
def test_nombre_et_total_d_origine_d_une_remise_en_double(etat, tmp_path):
    xml = remise(tx("E1", "100.00"), tx("E2", "50.00"), tx("E3", "7.00", "NL91ABNA0417164300"))
    lancer(etat, tmp_path, xml)
    [chemin] = lancer(etat, tmp_path, xml, nom="run2").pain002
    document = etree.parse(str(chemin))
    assert document.findtext(".//p:OrgnlNbOfTxs", namespaces=P2) == "3"
    assert document.findtext(".//p:OrgnlCtrlSum", namespaces=P2) == "157.00"


@pytest.mark.regle("RG-19", "RG-02", "RG-15")
def test_rejet_d_un_entrepose_pas_masque_par_le_rejet_de_la_remise_en_double(etat, tmp_path):
    """Le lundi, la remise du mercredi est renvoyée (rejet AM05 de la remise)
    et son virement entreposé est rejeté faute de provision : deux comptes
    rendus distincts, sinon le client ignore le second rejet."""
    xml = remise(tx("SAM", "9000.00"), date_execution=SAMEDI)
    lancer(etat, tmp_path, xml)
    lancer(etat, tmp_path, remise(tx("JEU", "5000.00"), msg_id="M2"), jour=date(2026, 12, 3), nom="run2")
    cr = lancer(etat, tmp_path, xml, jour=LUNDI, nom="run3")
    documents = [etree.parse(str(chemin)) for chemin in cr.pain002]
    assert [d.findtext(".//p:Rsn/p:Cd", namespaces=P2) for d in documents] == ["AM05", "AM04"]
    assert documents[0].findtext(".//p:OrgnlNbOfTxs", namespaces=P2) == "1"
    assert documents[1].findtext(".//p:OrgnlEndToEndId", namespaces=P2) == "SAM"


@pytest.mark.regle("RG-19")
def test_deux_clients_de_meme_msgid_recoivent_chacun_leur_compte_rendu(tmp_path):
    """Deux clients emploient le même MsgId. Leurs virements entreposés sont
    rejetés le même lundi : aucun ne doit voir la référence de l'autre."""
    comptes = (IBAN_DONNEUR, "FR7630004000031234567890143")
    etat = tmp_path / "etat"
    initialiser(etat, [{"CPT-IBAN": iban, "CPT-STATUT": "O", "CPT-SOLDE": Decimal("100"), "CPT-TITULAIRE": "X"}
                       for iban in comptes],
                {"PRM-DUREE-MSG": 30, "PRM-DUREE-DOUBLON": 30, "PRM-HORIZON": 365},
                (date(2026, 11, 1), date(2027, 12, 31)))
    for n, iban in enumerate(comptes):
        cr = lancer(etat, tmp_path, remise(tx(f"CLIENT-{n}", "500.00"), msg_id="VIR-001", iban=iban,
                                           date_execution=SAMEDI), nom=f"run{n}")
        assert len(cr.entreposes) == n + 1
    cr = lancer(etat, tmp_path, None, jour=LUNDI, nom="lundi")
    references = [[v.text for v in etree.parse(str(chemin)).iterfind(".//p:OrgnlEndToEndId", P2)]
                  for chemin in cr.pain002]
    assert sorted(references) == [["CLIENT-0"], ["CLIENT-1"]]


@pytest.mark.regle("RG-19")
def test_rejet_d_origine_inconnue_n_est_pas_emis():
    """Un VIRREJ d'une version précédente (150 octets) serait lu de travers."""
    rejet = e.lire(e.VIRREJ, e.ecrire(e.VIRREJ, {"REJ-MSG-ID": "M", "REJ-NIVEAU": "F", "REJ-CODE-ISO": "AM05"}))
    with pytest.raises(sorties.ErreurEmission, match="origine"):
        sorties.pain002([rejet], J, 2)


# --- Relecture avant livraison --------------------------------------------------------

@pytest.mark.technique("norme de codage 3.7")
@pytest.mark.parametrize("programme", list(FICHIERS))
def test_longueur_declaree_dans_chaque_fd(programme):
    """RECORD CONTAINS doit valoir la longueur de l'enregistrement qui suit.
    GnuCOBOL laisse passer un écart ; Enterprise COBOL peut le refuser.
    Norme 3.7 : BLOCK CONTAINS 0 est exigé dans chaque FD."""
    source = (RACINE / "src" / "batch" / f"{programme}.cbl").read_text(encoding="utf-8")
    fichiers = re.findall(r"FD +(\S+) +RECORDING MODE IS F +BLOCK CONTAINS 0 RECORDS\s+"
                          r"RECORD CONTAINS (\d+) CHARACTERS\.\s+"
                          r"(?:COPY CP(\w+)\.|01 +\S+ +PIC X\((\d+)\)\.)", source)
    assert len(fichiers) == source.count(" FD ")
    for nom, declaree, copybook, zone in fichiers:
        reelle = e.longueur(e.DISPOSITIONS[copybook]) if copybook else int(zone)
        assert int(declaree) == reelle, nom


@pytest.mark.technique("norme de codage 2.1")
@pytest.mark.parametrize("module", ["SPVIRBIC", "SPVIRCAR", "SPVIRDAT", "SPVIRIBA", "SPVIRMNT"])
def test_codes_retour_nommes_dans_les_sous_programmes(module):
    """Norme 2.1 et section 1 : un code retour se pose par son niveau 88, déclaré
    dans le copybook d'interface, et le préfixe LS- est interdit."""
    source = (RACINE / "src" / "cobol" / f"{module}.cbl").read_text(encoding="utf-8")
    code = "\n".join(ligne for ligne in source.splitlines() if ligne[6:7] != "*")
    assert re.findall(r"\b\w+-RC\b", code) == []
    assert re.findall(r"\bLS-\w+", code) == []


@pytest.mark.technique("portabilité, ADR 0002")
def test_constructions_au_comportement_variable():
    """ADR 0002. INTEGER-OF-DATE exige une date réelle : GnuCOBOL rend 0, Visual COBOL
    arrête le programme. ACCEPT enchaîne les lignes sur z/OS jusqu'à remplir la zone."""
    code = {f.stem: "\n".join(ligne for ligne in f.read_text(encoding="utf-8").splitlines() if ligne[6:7] != "*")
            for dossier in ("src/batch", "src/cobol", "tests/cobol") for f in (RACINE / dossier).glob("*.cbl")}
    assert [nom for nom, source in code.items() if "INTEGER-OF-DATE" in source] == ["SPVIRDAT"]
    assert [nom for nom, source in code.items() if re.search(r"\bACCEPT\b", source)] == []


@pytest.mark.regle("RG-21")
def test_donnees_sur_disque_avant_la_bascule(etat, tmp_path, monkeypatch):
    """Si le disque ne confirme pas l'écriture, la génération n'est pas activée."""
    def panne(_descripteur):
        raise OSError("disque en panne")
    monkeypatch.setattr(chaine.os, "fsync", panne)
    cr = lancer(etat, tmp_path, remise(tx("E1", "1.00")))
    assert cr.etapes["STEP060"] == 12 and cr.generation is None
    assert generation_courante(etat) == "G0001"


@pytest.mark.technique("fichier d'entrée abîmé, code retour 12")
def test_fichier_des_comptes_vide_refuse(etat, tmp_path):
    (etat / "G0001" / "VIRCPT.dat").write_bytes(b"")
    cr = lancer(etat, tmp_path, remise(tx("E1", "1.00")))
    assert cr.code_retour == 12 and cr.generation is None
    assert "VIRCPT" in "\n".join(cr.journal)


@pytest.mark.regle("RG-01")
def test_schema_abime_rend_12(etat, tmp_path):
    abime = tmp_path / "abime.xsd"
    abime.write_text("<xs:schema")
    cr = chaine.executer(etat, J, remise(tx("E1", "1.00")), tmp_path / "run", abime)
    assert cr.code_retour == 12 and cr.generation is None


@pytest.mark.regle("RG-18", "RG-19")
def test_schema_de_sortie_abime_rend_12(etat, tmp_path, monkeypatch):
    lancer(etat, tmp_path, remise(tx("E1", "1.00")))
    abime = tmp_path / "abime.xsd"
    abime.write_text("<xs:schema")
    monkeypatch.setattr(sorties, "XSD_PACS008", abime)
    assert sorties.emettre(etat / "G0002", J, tmp_path / "relance").code_retour == 12


@pytest.mark.regle("RG-01")
@pytest.mark.parametrize("brut, attendu", [
    (b"<!-- <MsgId>ANCIEN</MsgId> --><MsgId>NOUVEAU</MsgId>", "NOUVEAU"),
    (b"<MsgId>" + "é".encode() * 30 + b"</MsgId>", "é" * 30),
    (b"<MsgId>" + b"X" * 40 + b"</MsgId>", "X" * 35),
])
def test_msgid_d_une_remise_non_conforme(brut, attendu):
    xml = remise(tx("E1", "1.00"), msg_id="REF")
    assert xml.count(b"<MsgId>REF</MsgId>") == 1
    xml = xml.replace(b"<MsgId>REF</MsgId>", brut).replace(b"<PmtMtd>TRF</PmtMtd>", b"<PmtMtd>ZZZ</PmtMtd>")
    [rejet] = convertir(xml, XSD).rejets
    assert (rejet.code, rejet.msg_id) == ("FF01", attendu)
