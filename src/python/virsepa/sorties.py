"""Adaptateur de sortie (STEP070) : messages ISO 20022 de la journée.

Il lit les fichiers du jour rangés dans la génération que STEP060 vient de
créer (VIREMI, virements émis ; VIRREJ, rejets) et produit :

  RG-19  un compte rendu pain.002.001.10 par remise qui a des rejets ce
         jour-là, et aucun pour une remise sans rejet. Statuts possibles
         (guide EPC132-08) : RJCT au niveau de la remise (rejet de niveau F),
         du lot (niveau L) ou du virement (niveau T) ;
  RG-18  un pacs.008.001.08 des virements émis, adressé au système de
         compensation (règlement CLRG). La date de règlement
         interbancaire est la date d'exécution retenue par PGVIRCTL : un jour
         ouvrable T2, jamais avant la date demandée, et dans le délai
         d'exécution de la directive (UE) 2015/2366 (fin du jour ouvrable
         suivant le moment de réception, art. 83). La chaîne fait mieux :
         D+0, le jour de réception, ou le jour d'échéance pour un virement
         entreposé (moment de réception différé, art. 78).

Les messages sont validés contre les schémas de l'EPC avant d'être écrits.
Ils ne dépendent que des fichiers de la génération et de la date : relancer
l'étape seule redonne les mêmes octets (reprise, ADR 0005 et 0007).

Usage :
    python -m virsepa.sorties <génération> <AAAA-MM-JJ> <dossier de sortie>
Code retour : 0 normal, 4 virement réglé en retard (émis, mais signalé),
12 erreur technique (fichier absent ou abîmé, message invalide, date de
règlement fausse, BIC introuvable, panne d'écriture) : rien n'est émis.
"""

from __future__ import annotations

import os
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from lxml import etree

from virsepa import annuaire
from virsepa import calendrier as cal
from virsepa import enregistrements as e

RACINE = Path(__file__).resolve().parents[3]
BIC_BANQUE = "TRNVFRP0"
NS_PAIN002 = "urn:iso:std:iso:20022:tech:xsd:pain.002.001.10"
NS_PACS008 = "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"
XSD_PAIN002 = RACINE / "schemas/EPC132-08_2025_V1.0_pain.002.001.10.xsd"
XSD_PACS008 = RACINE / "schemas/EPC115-06_2025_V1.0_pacs.008.001.08.xsd"
# Heure de création des messages : fixe, pour qu'une relance redonne les
# mêmes octets. C'est l'heure de fin de la chaîne de nuit.
HEURE_CREATION = "21:30:00"


class ErreurEmission(Exception):
    """Erreur d'exploitation : rien n'est émis, code retour 12."""


@dataclass
class Emission:
    code_retour: int = 0
    pacs008: Path | None = None
    pain002: list[Path] = field(default_factory=list)
    message: str = ""
    alertes: list[str] = field(default_factory=list)


def _date(aaaammjj: int) -> date:
    return datetime.strptime(f"{aaaammjj:08d}", "%Y%m%d").date()


def _montant(valeur: Decimal) -> str:
    return f"{valeur:.2f}"


# --- RG-18 : date de règlement ---------------------------------------------------

def date_reglement(virement: dict, jour: date) -> date:
    """Date de règlement interbancaire d'un virement émis le jour donné."""
    retenue = _date(virement["TRN-DATE-EXEC"])
    demandee = _date(virement["TRN-REQ-DATE"])
    e2e = virement["TRN-E2E-ID"]
    if retenue != jour:
        raise ErreurEmission(f"{e2e} : date d'exécution {retenue} émise le {jour}")
    if not cal.est_ouvrable(retenue):
        raise ErreurEmission(f"{e2e} : {retenue} n'est pas un jour ouvrable T2")
    if retenue < demandee:
        raise ErreurEmission(f"{e2e} : réglé le {retenue}, avant la date demandée {demandee}")
    return retenue


def retard(virement: dict) -> str | None:
    """Alerte si un virement entreposé est réglé après son échéance, le premier
    jour ouvrable à partir de la date demandée (jour de traitement manqué).

    Le compte est déjà débité : retenir le virement aggraverait le retard. Il
    part donc, et l'exploitation est prévenue par le code retour 4."""
    if virement["TRN-ORIGINE"] != "E":
        return None
    echeance, retenue = _date(virement["TRN-REQ-DATE"]), _date(virement["TRN-DATE-EXEC"])
    while not cal.est_ouvrable(echeance):
        echeance += timedelta(days=1)
    if retenue <= echeance:
        return None
    return f"RETARD {virement['TRN-E2E-ID']} : échu le {echeance}, réglé le {retenue}"


def numero_generation(generation: Path) -> int:
    """Numéro de la génération lue (G0002 -> 2). Il entre dans l'identifiant de
    chaque message : unique même si la chaîne passe deux fois le même jour, et
    inchangé quand on relance l'étape sur la même génération."""
    trouve = re.fullmatch(r"G(\d{4,})", generation.name)
    if not trouve:
        raise ErreurEmission(f"{generation} n'est pas une génération G0001, G0002…")
    return int(trouve.group(1)) % 10000


# --- Construction XML -------------------------------------------------------------

def _sous(parent, espace: str, nom: str, texte: str | None = None, **attributs):
    element = etree.SubElement(parent, f"{{{espace}}}{nom}", **attributs)
    if texte is not None:
        element.text = texte
    return element


def _document(espace: str, racine: str):
    document = etree.Element(f"{{{espace}}}Document", nsmap={None: espace})
    return document, _sous(document, espace, racine)


def _valider(document, chemin_xsd: Path, quoi: str) -> bytes:
    schema = etree.XMLSchema(etree.parse(str(chemin_xsd)))
    if not schema.validate(document):
        raise ErreurEmission(f"{quoi} non conforme au schéma EPC : {schema.error_log.last_error}")
    return etree.tostring(document, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# --- RG-19 : pain.002 -----------------------------------------------------------------

def _motif(parent, code: str) -> None:
    s = _sous(parent, NS_PAIN002, "StsRsnInf")
    _sous(_sous(_sous(_sous(s, NS_PAIN002, "Orgtr"), NS_PAIN002, "Id"), NS_PAIN002, "OrgId"),
          NS_PAIN002, "AnyBIC", BIC_BANQUE)
    _sous(_sous(s, NS_PAIN002, "Rsn"), NS_PAIN002, "Cd", code)


def _nombre_et_total(parent, rejet: dict) -> None:
    if rejet["REJ-NB-TX"]:
        _sous(parent, NS_PAIN002, "OrgnlNbOfTxs", str(rejet["REJ-NB-TX"]))
        _sous(parent, NS_PAIN002, "OrgnlCtrlSum", _montant(rejet["REJ-MONTANT"]))


def _reference(rejet: dict, zone: str) -> str:
    """Identifiant du client, rendu à l'identique avec ses espaces de bord
    (RG-19). Un caractère que XML ou VIRREJ ne sait pas porter, hors du jeu de
    l'EPC auquel le pain.002 est tenu aussi, devient « ? » ; un vide NOTPROVIDED."""
    texte = e.rendre_bords(rejet[zone], rejet[f"{zone}-BORDS"])
    return re.sub(r"[\x00-\x1f\x7f-\x9f\xa0]", "?", texte) or "NOTPROVIDED"


def _comptes_rendus(rejets: list[dict]) -> list[tuple[str, list[dict]]]:
    """Rejets regroupés par compte rendu, par identifiant de remise croissant.

    Le MsgId ne suffit pas : deux clients peuvent employer le même, et une
    remise renvoyée (rejet F de RG-02) peut croiser le rejet d'un virement
    entreposé de l'envoi d'origine. Les rejets de la remise du jour, reçue d'un
    seul client, vont ensemble ; ceux de l'entrepôt sont séparés par compte
    débité, pour qu'aucun client ne reçoive les références d'un autre."""
    groupes: dict[tuple, list[dict]] = defaultdict(list)
    for rejet in rejets:
        if rejet["REJ-ORIGINE"] not in ("R", "E"):
            raise ErreurEmission(f"VIRREJ : origine {rejet['REJ-ORIGINE']!r} inconnue")
        entrepose = rejet["REJ-ORIGINE"] == "E"
        compte = rejet["REJ-DBTR-IBAN"] if entrepose else ""
        groupes[_reference(rejet, "REJ-MSG-ID"), entrepose, compte].append(rejet)
    resultat = []
    for (msg_id, _, _), liste in sorted(groupes.items()):
        fichier = [r for r in liste if r["REJ-NIVEAU"] == "F"]
        if fichier:  # nombre et total du fichier reçu, rejets de l'adaptateur compris
            liste = [fichier[0] | {
                "REJ-NB-TX": sum(r["REJ-NB-TX"] for r in liste),
                "REJ-MONTANT": sum((r["REJ-MONTANT"] for r in liste), Decimal(0))}]
        resultat.append((msg_id, liste))
    return resultat


def pain002(rejets: list[dict], jour: date, generation: int) -> list[tuple[str, bytes]]:
    """Un compte rendu par remise rejetée en tout ou partie, par identifiant
    de remise croissant. Rend des couples (identifiant de remise, XML)."""
    messages = []
    for numero, (msg_id, liste) in enumerate(_comptes_rendus(rejets), start=1):
        document, rapport = _document(NS_PAIN002, "CstmrPmtStsRpt")
        entete = _sous(rapport, NS_PAIN002, "GrpHdr")
        identifiant = f"TRNV-STS-{jour:%Y%m%d}-{generation:04d}-{numero:04d}"
        _sous(entete, NS_PAIN002, "MsgId", identifiant)
        _sous(entete, NS_PAIN002, "CreDtTm", f"{jour.isoformat()}T{HEURE_CREATION}")
        _sous(_sous(_sous(entete, NS_PAIN002, "DbtrAgt"), NS_PAIN002, "FinInstnId"),
              NS_PAIN002, "BICFI", BIC_BANQUE)
        groupe = _sous(rapport, NS_PAIN002, "OrgnlGrpInfAndSts")
        _sous(groupe, NS_PAIN002, "OrgnlMsgId", msg_id)
        _sous(groupe, NS_PAIN002, "OrgnlMsgNmId", "pain.001.001.09")
        fichier = [r for r in liste if r["REJ-NIVEAU"] == "F"]
        if fichier:  # toute la remise : statut de groupe, sans détail
            _nombre_et_total(groupe, fichier[0])
            _sous(groupe, NS_PAIN002, "GrpSts", "RJCT")
            for rejet in fichier:
                _motif(groupe, rejet["REJ-CODE-ISO"])
        else:
            # Un client peut nommer deux lots pareil : un lot rejeté en entier a
            # son propre bloc, sinon il cacherait les rejets de son homonyme.
            par_lot: dict[tuple, list[dict]] = defaultdict(list)
            for rang, rejet in enumerate(liste):
                entier = rang if rejet["REJ-NIVEAU"] == "L" else None
                par_lot[_reference(rejet, "REJ-PMTINF-ID"), entier].append(rejet)
            for (pmtinf_id, entier), rejets_lot in par_lot.items():
                lot = _sous(rapport, NS_PAIN002, "OrgnlPmtInfAndSts")
                _sous(lot, NS_PAIN002, "OrgnlPmtInfId", pmtinf_id)
                if entier is not None:
                    _nombre_et_total(lot, rejets_lot[0])
                    _sous(lot, NS_PAIN002, "PmtInfSts", "RJCT")
                    _motif(lot, rejets_lot[0]["REJ-CODE-ISO"])
                    continue
                for rejet in sorted(rejets_lot, key=lambda r: r["REJ-SEQ"]):
                    virement = _sous(lot, NS_PAIN002, "TxInfAndSts")
                    _sous(virement, NS_PAIN002, "StsId", f"{identifiant}-{rejet['REJ-SEQ']:07d}")
                    _sous(virement, NS_PAIN002, "OrgnlEndToEndId", _reference(rejet, "REJ-E2E-ID"))
                    _sous(virement, NS_PAIN002, "TxSts", "RJCT")
                    _motif(virement, rejet["REJ-CODE-ISO"])
        messages.append((msg_id, _valider(document, XSD_PAIN002, f"pain.002 {identifiant}")))
    return messages


# --- RG-18 : pacs.008 -----------------------------------------------------------------

def _partie(parent, nom: str, virement: dict) -> None:
    """Donneur d'ordre (Dbtr) ou bénéficiaire (Cdtr) : son nom et toute
    l'adresse reçue du client, dans l'ordre du schéma."""
    prefixe = f"TRN-{nom.upper()}"
    partie = _sous(parent, NS_PACS008, nom)
    _sous(partie, NS_PACS008, "Nm", virement[f"{prefixe}-NAME"])
    champs = [(champ, valeur) for champ, zone in e.CHAMPS_ADRESSE if (valeur := virement[f"{prefixe}-{zone}"])]
    if champs:
        adresse = _sous(partie, NS_PACS008, "PstlAdr")
        for champ, valeur in champs:
            _sous(adresse, NS_PACS008, champ, valeur)


def _compte(parent, nom: str, iban: str) -> None:
    _sous(_sous(_sous(parent, NS_PACS008, nom), NS_PACS008, "Id"), NS_PACS008, "IBAN", iban)


def _agent(parent, nom: str, bic: str) -> None:
    _sous(_sous(_sous(parent, NS_PACS008, nom), NS_PACS008, "FinInstnId"), NS_PACS008, "BICFI", bic)


def pacs008(emis: list[dict], jour: date, generation: int) -> bytes | None:
    """Le message des virements émis du jour, ou None s'il n'y en a pas."""
    if not emis:
        return None
    dates = {date_reglement(v, jour) for v in emis}
    [reglement] = dates  # tous réglés le jour même (date_reglement l'a vérifié)
    document, transfert = _document(NS_PACS008, "FIToFICstmrCdtTrf")
    entete = _sous(transfert, NS_PACS008, "GrpHdr")
    _sous(entete, NS_PACS008, "MsgId", f"TRNV-SCT-{jour:%Y%m%d}-{generation:04d}")
    _sous(entete, NS_PACS008, "CreDtTm", f"{jour.isoformat()}T{HEURE_CREATION}")
    _sous(entete, NS_PACS008, "NbOfTxs", str(len(emis)))
    total = sum((v["TRN-AMOUNT"] for v in emis), Decimal(0))
    _sous(entete, NS_PACS008, "TtlIntrBkSttlmAmt", _montant(total), Ccy="EUR")
    _sous(entete, NS_PACS008, "IntrBkSttlmDt", reglement.isoformat())
    _sous(_sous(entete, NS_PACS008, "SttlmInf"), NS_PACS008, "SttlmMtd", "CLRG")
    _sous(_sous(_sous(entete, NS_PACS008, "PmtTpInf"), NS_PACS008, "SvcLvl"), NS_PACS008, "Cd", "SEPA")
    _agent(entete, "InstgAgt", BIC_BANQUE)
    for rang, v in enumerate(emis, start=1):
        bic_benef = v["TRN-CDTR-BIC"] or annuaire.bic_de(v["TRN-CDTR-IBAN"])
        if not bic_benef:
            raise ErreurEmission(f"{v['TRN-E2E-ID']} : BIC introuvable pour {v['TRN-CDTR-IBAN']}")
        t = _sous(transfert, NS_PACS008, "CdtTrfTxInf")
        identifiants = _sous(t, NS_PACS008, "PmtId")
        _sous(identifiants, NS_PACS008, "EndToEndId", e.rendre_bords(v["TRN-E2E-ID"], v["TRN-E2E-ID-BORDS"]))
        _sous(identifiants, NS_PACS008, "TxId", f"TRNV{jour:%Y%m%d}{generation:04d}{rang:07d}")
        _sous(t, NS_PACS008, "IntrBkSttlmAmt", _montant(v["TRN-AMOUNT"]), Ccy="EUR")
        _sous(t, NS_PACS008, "ChrgBr", "SLEV")
        _partie(t, "Dbtr", v)
        _compte(t, "DbtrAcct", v["TRN-DBTR-IBAN"])
        _agent(t, "DbtrAgt", BIC_BANQUE)
        _agent(t, "CdtrAgt", bic_benef)
        _partie(t, "Cdtr", v)
        _compte(t, "CdtrAcct", v["TRN-CDTR-IBAN"])
        if v["TRN-RMT-USTRD"]:
            _sous(_sous(t, NS_PACS008, "RmtInf"), NS_PACS008, "Ustrd", v["TRN-RMT-USTRD"])
    return _valider(document, XSD_PACS008, "pacs.008")


# --- Étape complète ----------------------------------------------------------------

def _ecrire(sortie: Path, messages: dict[str, bytes], perimes: str) -> None:
    """Écrit tous les messages ou aucun : d'abord sous un nom provisoire, puis
    renommés une fois le dernier écrit. Les fichiers d'un passage précédent de
    la même génération (motif perimes) sont retirés, pour qu'aucun message
    périmé ne parte avec les bons."""
    sortie.mkdir(parents=True, exist_ok=True)
    provisoires = {sortie / nom: sortie / f"{nom}.tmp" for nom in messages}
    try:
        for provisoire, octets in zip(provisoires.values(), messages.values(), strict=True):
            provisoire.write_bytes(octets)
        for ancien in sortie.glob(perimes):
            if ancien not in provisoires:
                ancien.unlink()
        for chemin, provisoire in provisoires.items():
            os.replace(provisoire, chemin)
    except OSError:
        for provisoire in provisoires.values():
            provisoire.unlink(missing_ok=True)
        raise


def emettre(generation: Path, jour: date, sortie: Path) -> Emission:
    """STEP070 : messages du jour à partir d'une génération. Rien n'est écrit
    si un seul message est en erreur."""
    try:
        numero = numero_generation(generation)
        emis = e.lire_fichier(e.VIRTRN, generation / "VIREMI.dat")
        rejets = e.lire_fichier(e.VIRREJ, generation / "VIRREJ.dat")
        message_pacs, comptes_rendus = pacs008(emis, jour, numero), pain002(rejets, jour, numero)
        suffixe = f"{jour:%Y%m%d}-{generation.name}"
        messages = {f"pacs008-{suffixe}.xml": message_pacs} if message_pacs else {}
        messages |= {f"pain002-{suffixe}-{n:04d}.xml": xml for n, (_, xml) in enumerate(comptes_rendus, start=1)}
        _ecrire(sortie, messages, f"pa*-{suffixe}*.xml")
    except (ErreurEmission, OSError, ValueError, etree.LxmlError) as erreur:
        return Emission(code_retour=12, message=str(erreur))
    alertes = [alerte for v in emis if (alerte := retard(v))]
    return Emission(code_retour=4 if alertes else 0, alertes=alertes,
                    pacs008=sortie / f"pacs008-{suffixe}.xml" if message_pacs else None,
                    pain002=[sortie / nom for nom in messages if nom.startswith("pain002")])


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    generation, jour, sortie = Path(argv[0]), date.fromisoformat(argv[1]), Path(argv[2])
    resultat = emettre(generation, jour, sortie)
    for alerte in resultat.alertes:
        print(f"PGVIRADS - {alerte}", file=sys.stderr)
    if resultat.code_retour > 4:
        print(f"PGVIRADS - ERREUR : {resultat.message}", file=sys.stderr)
    else:
        print(f"PGVIRADS - pacs.008 : {'1' if resultat.pacs008 else '0'}, "
              f"pain.002 : {len(resultat.pain002)}")
    return resultat.code_retour


if __name__ == "__main__":
    sys.exit(main())
