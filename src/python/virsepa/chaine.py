"""Orchestrateur de la chaîne BANCAIRE-VIR (job VIRJ0100).

Les étapes reprennent celles du JCL de référence (jcl/VIRJ0100.jcl) :

  STEP010  PGVIRADE  remise pain.001 -> VIRTRN du jour (Python)
  STEP020  concaténation : entrepôt de la veille, puis VIRTRN du jour
  STEP030  PGVIRCTL    contrôles, dates, entreposage (COBOL)
  STEP040  PGVIRIMP    imputation sur le fichier des comptes (COBOL)
  STEP045  PGVIRPUR    purge de l'historique : gardé ou archivé (COBOL)
  STEP050  PGVIRBCL    contrôle de bouclage (COBOL)
  STEP060  validation : nouvelle génération des fichiers permanents
  STEP070  PGVIRADS  messages ISO 20022 : pacs.008 et pain.002 (Python)

Les fichiers permanents (comptes, historique, remises reçues, entrepôt,
calendrier, paramètres) vivent dans des générations G0001, G0002…, comme
des GDG z/OS. Une exécution lit la génération courante et n'écrit que dans
son dossier de travail ; la nouvelle génération n'est créée qu'à la fin,
si aucune étape n'a rendu plus de 4, puis le pointeur COURANT est basculé
en une seule opération. Une exécution interrompue ne laisse donc aucune
trace : la relancer donne le même résultat, sans double imputation (RG-21).

Les programmes COBOL lisent et écrivent leurs fichiers par leur nom de DD,
transmis en variable d'environnement DD_<nom> (convention GnuCOBOL).
"""

from __future__ import annotations

import fcntl
import os
import shutil
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from lxml import etree

from virsepa import calendrier as cal
from virsepa import enregistrements as e
from virsepa import sorties
from virsepa.remise import convertir

RACINE = Path(__file__).resolve().parents[3]
# Position (base 0) de TRN-ORIGINE dans VIRTRN.
POS_ORIGINE = e.positions(e.VIRTRN)["TRN-ORIGINE"][0] - 1
BUILD = Path(os.environ.get("VIRSEPA_BUILD", RACINE / "build"))
PERMANENTS = {"VIRCPT": e.VIRCPT, "VIRHIS": e.VIRHIS, "VIRMSG": e.VIRMSG, "VIRATT": e.VIRTRN,
              "VIRCAL": e.VIRCAL, "VIRPRM": e.VIRPRM}
# Seuls codes retour que rendent les programmes de la chaîne.
CODES_RETOUR = (0, 4, 12, 16)


@dataclass
class CompteRendu:
    travail: Path
    en_cours: str = "STEP010"
    etapes: dict[str, int] = field(default_factory=dict)
    generation: str | None = None
    emis: list[dict] = field(default_factory=list)
    entreposes: list[dict] = field(default_factory=list)
    rejets: list[dict] = field(default_factory=list)
    bouclage: dict[str, tuple[int, Decimal]] = field(default_factory=dict)
    journal: list[str] = field(default_factory=list)
    pacs008: Path | None = None
    pain002: list[Path] = field(default_factory=list)

    @property
    def code_retour(self) -> int:
        return max(self.etapes.values(), default=0)


def lire(chemin: Path, dispo) -> list[dict]:
    """Enregistrements d'un fichier du jour, vide si son étape n'a pas tourné."""
    if not chemin.exists():
        return []
    return e.lire_fichier(dispo, chemin)


def ecrire(chemin: Path, dispo, valeurs: list[dict]) -> None:
    chemin.write_bytes(b"".join(e.ecrire(dispo, v) for v in valeurs))


def generation_courante(dossier: Path) -> str:
    return (dossier / "COURANT").read_text().strip()


def _synchroniser(chemin: Path) -> None:
    """Attend que le disque ait reçu le fichier (ou les entrées du dossier) :
    sans cela, une coupure de courant peut laisser des fichiers vides derrière
    un pointeur COURANT déjà basculé."""
    descripteur = os.open(chemin, os.O_RDONLY)
    try:
        os.fsync(descripteur)
    finally:
        os.close(descripteur)


def _basculer(dossier: Path, generation: str) -> None:
    temporaire = dossier / "COURANT.tmp"
    temporaire.write_text(generation + "\n")
    _synchroniser(temporaire)
    os.replace(temporaire, dossier / "COURANT")


@contextmanager
def verrou(dossier: Path):
    """Un seul traitement à la fois sur un même état : deux passages simultanés
    partiraient des mêmes soldes. Le système lève le verrou si l'un meurt."""
    with open(dossier / "VERROU", "w") as fichier:
        try:
            fcntl.flock(fichier, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as erreur:
            raise OSError(f"une chaîne est déjà en cours sur {dossier}") from erreur
        yield


def publier(dossier: Path, fichiers: dict[str, bytes]) -> str:
    """Crée la génération qui suit la courante, puis la désigne par COURANT.
    Tout est sur le disque avant la bascule ; interrompue avant, elle ne laisse
    qu'un dossier que COURANT ne désigne pas. À appeler sous le verrou."""
    numero = int(generation_courante(dossier)[1:]) + 1
    nouvelle = dossier / f"G{numero:04d}"
    provisoire = dossier / f"G{numero:04d}.tmp"
    if provisoire.exists():
        shutil.rmtree(provisoire)
    provisoire.mkdir()
    for nom, octets in fichiers.items():
        (provisoire / f"{nom}.dat").write_bytes(octets)
    # Reste d'une coupure entre le renommage et la bascule : COURANT ne l'a
    # jamais désignée, et le verrou garantit que personne ne s'en sert.
    if nouvelle.exists():
        shutil.rmtree(nouvelle)
    for chemin in (*provisoire.iterdir(), provisoire):
        _synchroniser(chemin)
    os.replace(provisoire, nouvelle)
    _synchroniser(dossier)
    _basculer(dossier, nouvelle.name)
    return nouvelle.name


def initialiser(dossier: Path, comptes: list[dict], parametres: dict,
                calendrier: tuple[date, date]) -> None:
    """Crée la génération G0001 des fichiers permanents."""
    g = dossier / "G0001"
    g.mkdir(parents=True)
    ecrire(g / "VIRCPT.dat", e.VIRCPT, sorted(comptes, key=lambda c: c["CPT-IBAN"]))
    for nom in ("VIRHIS", "VIRMSG", "VIRATT"):
        (g / f"{nom}.dat").write_bytes(b"")
    (g / "VIRCAL.dat").write_bytes(cal.enregistrements(*calendrier))
    ecrire(g / "VIRPRM.dat", e.VIRPRM, [{"PRM-DATE-TRT": 0} | parametres])
    _basculer(dossier, "G0001")


def _lancer(programme: str, dd: dict[str, Path], cr: CompteRendu) -> int:
    env = dict(os.environ, COB_LIBRARY_PATH=str(BUILD))
    env.update({f"DD_{nom}": str(chemin) for nom, chemin in dd.items()})
    resultat = subprocess.run([str(BUILD / programme)], env=env, capture_output=True, text=True,
                              errors="replace")
    cr.journal += resultat.stdout.splitlines() + resultat.stderr.splitlines()
    if resultat.returncode not in CODES_RETOUR:
        # Programme planté : 1 pour une erreur d'exécution COBOL, négatif pour un
        # signal. Pris tel quel, ce code passerait pour « 4 ou moins ».
        cr.journal.append(f"{programme} - FIN ANORMALE, CODE {resultat.returncode}")
        return 12
    return resultat.returncode


def executer(dossier: Path, jour: date, remise: bytes | None, travail: Path, xsd: Path,
             arret_avant: str | None = None,
             fin_adresses_non_structurees: date | None = None) -> CompteRendu:
    """Déroule la chaîne. Tout incident (fichier absent ou abîmé, panne
    d'écriture, chaîne déjà en cours) rend 12 sur l'étape en cours."""
    travail.mkdir(parents=True, exist_ok=False)
    cr = CompteRendu(travail)
    try:
        with verrou(dossier):
            _derouler(cr, dossier, jour, remise, xsd, arret_avant, fin_adresses_non_structurees)
    except (OSError, ValueError, etree.LxmlError) as erreur:
        cr.etapes[cr.en_cours] = 12
        cr.journal.append(f"{cr.en_cours} - ERREUR : {erreur}")
    return cr


def sorties_d_entrepot(entrepot: bytes) -> bytes:
    """Les virements entreposés repassent les contrôles avec l'origine E, comme
    le ferait sur z/OS un DFSORT COPY avec OUTREC OVERLAY=(596:C'E')."""
    relus = bytearray(entrepot)
    for debut in range(0, len(relus), e.longueur(e.VIRTRN)):
        relus[debut + POS_ORIGINE] = ord("E")
    return bytes(relus)


def _derouler(cr: CompteRendu, dossier: Path, jour: date, remise: bytes | None, xsd: Path,
              arret_avant: str | None, fin_adresses_non_structurees: date | None) -> None:
    travail = cr.travail
    courant = dossier / generation_courante(dossier)
    t = {nom: travail / f"{nom}.dat" for nom in (
        "VIRTRNR", "VIRREJA", "VIRRCU", "VIRTRN", "VIRPRM", "VIRVAL", "VIRATT", "VIRREJC", "VIRMSGN",
        "VIRCPTN", "VIRHISJ", "VIREMI", "VIRREJI", "VIRHISN", "VIRHISA")}

    def continuer(etape: str) -> bool:
        if etape == arret_avant or cr.code_retour > 4:
            return False
        cr.en_cours = etape
        return True

    for nom, dispo in PERMANENTS.items():
        try:
            donnees = e.octets_fichier(dispo, courant / f"{nom}.dat")
        except ValueError as erreur:
            if nom != "VIRATT":
                raise
            raise ValueError(f"{erreur} ; si l'entrepôt vient d'une version 0.4.x, "
                             "le convertir par python -m virsepa.reprise (ADR 0009)") from erreur
        if nom == "VIRCPT" and not donnees:  # sinon tout serait rejeté AC01
            raise ValueError(f"{courant / nom}.dat : aucun compte")

    # La génération garde la date de son traitement. Revenir avant elle
    # cacherait des doublons : la purge a archivé des virements (ADR 0011).
    [parametres] = lire(courant / "VIRPRM.dat", e.VIRPRM)
    date_trt = int(jour.strftime("%Y%m%d"))
    derniere = parametres["PRM-DATE-TRT"]
    if date_trt < derniere:
        raise ValueError(f"date de traitement {jour:%d/%m/%Y} antérieure au dernier passage "
                         f"({derniere % 100:02d}/{derniere // 100 % 100:02d}/{derniere // 10000})")
    parametres["PRM-DATE-TRT"] = date_trt

    # STEP010 : adaptateur d'entrée.
    if remise is None:
        t["VIRTRNR"].write_bytes(b"")
        t["VIRREJA"].write_bytes(b"")
        t["VIRRCU"].write_bytes(b"")
        cr.etapes["STEP010"] = 0
    else:
        (travail / "remise.xml").write_bytes(remise)
        conversion = convertir(remise, xsd)
        t["VIRTRNR"].write_bytes(b"".join(
            e.ecrire(e.VIRTRN, tr) for tr in conversion.transactions))
        t["VIRREJA"].write_bytes(b"".join(r.enregistrement() for r in conversion.rejets))
        t["VIRRCU"].write_bytes(conversion.enregistrement_recue())
        cr.etapes["STEP010"] = conversion.code_retour

    # STEP020 : entrepôt puis remise du jour, et paramètres du jour. Les virements
    # entreposés, acceptés plus tôt, passent les premiers devant la provision (RG-15).
    if continuer("STEP020"):
        t["VIRTRN"].write_bytes(sorties_d_entrepot((courant / "VIRATT.dat").read_bytes())
                                + t["VIRTRNR"].read_bytes())
        prm = dict(parametres)
        if fin_adresses_non_structurees:
            prm["PRM-FIN-ADR-NS"] = int(fin_adresses_non_structurees.strftime("%Y%m%d"))
        ecrire(t["VIRPRM"], e.VIRPRM, [prm])
        cr.etapes["STEP020"] = 0

    if continuer("STEP030"):
        cr.etapes["STEP030"] = _lancer("PGVIRCTL", {
            "VIRPRM": t["VIRPRM"], "VIRCAL": courant / "VIRCAL.dat", "VIRMSG": courant / "VIRMSG.dat",
            "VIRRCU": t["VIRRCU"], "VIRHIS": courant / "VIRHIS.dat", "VIRTRN": t["VIRTRN"],
            "VIRVAL": t["VIRVAL"],
            "VIRATT": t["VIRATT"], "VIRREJC": t["VIRREJC"], "VIRMSGN": t["VIRMSGN"]}, cr)

    if continuer("STEP040"):
        cr.etapes["STEP040"] = _lancer("PGVIRIMP", {
            "VIRPRM": t["VIRPRM"], "VIRCPT": courant / "VIRCPT.dat", "VIRVAL": t["VIRVAL"],
            "VIRCPTN": t["VIRCPTN"], "VIRHISJ": t["VIRHISJ"], "VIREMI": t["VIREMI"],
            "VIRREJI": t["VIRREJI"]}, cr)

    if continuer("STEP045"):
        cr.etapes["STEP045"] = _lancer("PGVIRPUR", {
            "VIRPRM": t["VIRPRM"], "VIRHIS": courant / "VIRHIS.dat", "VIRHISJ": t["VIRHISJ"],
            "VIRHISN": t["VIRHISN"], "VIRHISA": t["VIRHISA"]}, cr)

    if continuer("STEP050"):
        cr.etapes["STEP050"] = _lancer("PGVIRBCL", {
            "VIRRCU": t["VIRRCU"], "VIRREJA": t["VIRREJA"], "VIRATTV": courant / "VIRATT.dat",
            "VIRTRN": t["VIRTRN"], "VIREMI": t["VIREMI"], "VIRATT": t["VIRATT"],
            "VIRREJC": t["VIRREJC"], "VIRREJI": t["VIRREJI"], "VIRHISJ": t["VIRHISJ"],
            "VIRHIS": courant / "VIRHIS.dat", "VIRHISN": t["VIRHISN"], "VIRHISA": t["VIRHISA"],
            "VIRCPT": courant / "VIRCPT.dat", "VIRCPTN": t["VIRCPTN"]}, cr)
        for ligne in cr.journal:
            morceaux = ligne.split(";")
            if morceaux[0] == "PGVIRBCL" and len(morceaux) == 4 and morceaux[2].isdigit():
                cr.bouclage[morceaux[1].lower()] = (int(morceaux[2]), Decimal(int(morceaux[3])) / 100)

    # Rejets du jour : adaptateur d'entrée, contrôle, imputation.
    rejets = b"".join(p.read_bytes() for p in (t["VIRREJA"], t["VIRREJC"], t["VIRREJI"]) if p.exists())
    (travail / "VIRREJ.dat").write_bytes(rejets)

    # STEP060 : nouvelle génération, seulement si tout s'est bien passé.
    # Elle range aussi les virements archivés ce jour, et les émis et les
    # rejets du jour, entrées de STEP070.
    if "STEP050" in cr.etapes and continuer("STEP060"):
        cr.generation = publier(dossier, {
            "VIRCPT": t["VIRCPTN"].read_bytes(),
            "VIRHIS": t["VIRHISN"].read_bytes(),
            "VIRHISA": t["VIRHISA"].read_bytes(),
            "VIRMSG": t["VIRMSGN"].read_bytes(),
            "VIRATT": t["VIRATT"].read_bytes(),
            "VIRCAL": (courant / "VIRCAL.dat").read_bytes(),
            "VIRPRM": e.ecrire(e.VIRPRM, parametres),
            "VIREMI": t["VIREMI"].read_bytes(),
            "VIRREJ": (travail / "VIRREJ.dat").read_bytes()})
        cr.etapes["STEP060"] = 0

    # STEP070 : messages ISO 20022 (pacs.008 vers la place, pain.002 aux
    # clients), lus dans la génération créée. Seule, l'étape se relance sans
    # rien imputer (sorties.emettre).
    if "STEP060" in cr.etapes and continuer("STEP070"):
        emission = sorties.emettre(dossier / cr.generation, jour, travail / "sorties")
        cr.etapes["STEP070"] = emission.code_retour
        cr.pacs008, cr.pain002 = emission.pacs008, emission.pain002
        cr.journal += [f"PGVIRADS - {alerte}" for alerte in emission.alertes]
        if emission.message:
            cr.journal.append(f"PGVIRADS - ERREUR : {emission.message}")

    # Sorties du jour.
    cr.rejets = lire(travail / "VIRREJ.dat", e.VIRREJ)
    cr.emis = lire(t["VIREMI"], e.VIRTRN)
    cr.entreposes = lire(t["VIRATT"], e.VIRTRN)


def _demonstration(dossier: Path) -> int:
    """Remise synthétique de 3 lots et 60 virements, traitée du mercredi
    2 au lundi 7 décembre 2026 : virements du jour, entreposés, puis émis."""
    from datetime import timedelta

    from virsepa import generateur

    if dossier.exists():
        shutil.rmtree(dossier)
    # Graine 39 : un lot émis le 03/12, un le 04/12, un le lundi 07/12 avec un
    # rejet pour provision insuffisante (et donc un compte rendu pain.002).
    remise = generateur.generer(3, 20, 39)
    iban = remise.lots[0].iban_donneur
    initialiser(dossier / "etat",
                comptes=[{"CPT-IBAN": iban, "CPT-STATUT": "O", "CPT-SOLDE": Decimal("1450000.00"),
                          "CPT-DECOUVERT": Decimal("10000.00"), "CPT-TITULAIRE": remise.initiateur}],
                parametres={"PRM-FIN-ADR-NS": 0, "PRM-DUREE-MSG": 30, "PRM-DUREE-DOUBLON": 30,
                            "PRM-HORIZON": 365},
                calendrier=(date(2026, 11, 1), date(2027, 12, 31)))
    xsd = RACINE / "schemas/EPC132-08_2025_V1.0_pain.001.001.09.xsd"
    jour, xml, pire = date(2026, 12, 2), generateur.vers_xml(remise), 0
    print(f"Remise {remise.msg_id} : {sum(len(lot.transactions) for lot in remise.lots)} virements, "
          f"compte {iban}")
    while jour <= date(2026, 12, 7):
        if cal.est_ouvrable(jour):
            cr = executer(dossier / "etat", jour, xml, dossier / f"{jour:%Y%m%d}", xsd)
            [compte] = lire(dossier / "etat" / generation_courante(dossier / "etat") / "VIRCPT.dat",
                            e.VIRCPT)
            print(f"{jour:%d/%m/%Y} : RC {cr.code_retour:2d}  émis {len(cr.emis):2d}  "
                  f"entreposés {len(cr.entreposes):2d}  rejetés {len(cr.rejets):2d}  "
                  f"solde {compte['CPT-SOLDE']:>12}  génération {cr.generation}")
            for r in cr.rejets:
                print(f"    rejet {r['REJ-E2E-ID'] or r['REJ-MSG-ID']} {r['REJ-CODE-ISO']} {r['REJ-REGLE']}")
            for chemin in filter(None, [cr.pacs008, *cr.pain002]):
                print(f"    message {chemin.name}")
            pire, xml = max(pire, cr.code_retour), None
        jour += timedelta(days=1)
    return 0 if pire <= 4 else pire


if __name__ == "__main__":
    import sys

    sys.exit(_demonstration(Path(sys.argv[1] if len(sys.argv) > 1 else "build/demo")))
