"""Adaptateur d'entrée : remise pain.001.001.09 -> enregistrements VIRTRN.

Règles appliquées ici (dossier de spécifications, section 5) :
  RG-01  la remise est un XML bien formé et conforme au schéma XSD de
         l'EPC (EPC132-08 2025) ; sinon tout le fichier est rejeté (FF01) ;
  RG-03  le nombre (NbOfTxs) et le total (CtrlSum) déclarés égalent le
         contenu : au niveau du lot, le lot est rejeté (AM20 nombre, AM17
         total) ; dans l'en-tête, tout le fichier (AM19 nombre, AM16 total) ;
  RG-22  un virement « IBAN seul » (sans BIC de la banque du bénéficiaire)
         dont l'IBAN est bien formé mais d'une banque absente de l'annuaire
         est rejeté (RC04) : le pacs.008 exige ce BIC (ADR 0007 et 0014).
RG-02 (remise déjà reçue) est jugée par PGVIRCTL. L'adaptateur lui transmet
l'identifiant et l'émetteur de toute remise conforme au schéma, même rejetée
en entier ici (VIRRCU, ADR 0010), avec le nombre et le total des virements
reçus : PGVIRBCL vérifie qu'aucun ne s'est perdu en route (RG-20, ADR 0012).
Les autres règles relèvent du moteur COBOL. L'adaptateur ne décide rien
d'autre : il transporte les données et signale ce que les zones fixes ne
peuvent pas porter (TRN-AMT-FLAG, TRN-NOM-FLAG).

Usage :
    python -m virsepa.remise --xsd schema.xsd remise.xml VIRTRN.dat VIRREJ.dat VIRRCU.dat
Code retour : 0 aucun rejet, 4 rejets présents, 12 erreur technique.
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from dataclasses import dataclass, field
from decimal import ROUND_DOWN, Decimal
from pathlib import Path

from lxml import etree

from virsepa import annuaire
from virsepa import enregistrements as e

NS = {"p": "urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"}
MONTANT_MAXI = Decimal("999999999.99")
LONGUEUR_NOM = 70
# RG-03 : codes ISO du nombre faux et du total faux, selon le niveau (ADR 0014)
CODES_REMISE = ("AM19", "AM16")
CODES_LOT = ("AM20", "AM17")


@dataclass
class Rejet:
    niveau: str  # F fichier, L lot, T transaction
    code: str
    regle: str
    msg_id: str = ""
    pmtinf_id: str = ""
    seq: int = 0
    e2e: str = ""
    montant: Decimal = Decimal(0)
    nb_tx: int = 0
    msg_bords: str = ""
    pmtinf_bords: str = ""
    e2e_bords: str = ""

    def enregistrement(self) -> bytes:
        return e.ecrire(e.VIRREJ, {
            "REJ-MSG-ID-BORDS": self.msg_bords, "REJ-PMTINF-ID-BORDS": self.pmtinf_bords,
            "REJ-E2E-ID-BORDS": self.e2e_bords,
            "REJ-MSG-ID": self.msg_id, "REJ-PMTINF-ID": self.pmtinf_id, "REJ-SEQ": self.seq,
            "REJ-E2E-ID": self.e2e, "REJ-NIVEAU": self.niveau, "REJ-CODE-ISO": self.code,
            "REJ-REGLE": self.regle, "REJ-MONTANT": self.montant.quantize(Decimal("0.01"), ROUND_DOWN),
            "REJ-NB-TX": self.nb_tx, "REJ-ORIGINE": "R",
        })


@dataclass
class Conversion:
    transactions: list[dict] = field(default_factory=list)
    rejets: list[Rejet] = field(default_factory=list)
    recue: dict | None = None  # None : fichier non conforme au schéma

    def enregistrement_recue(self) -> bytes:
        return b"" if self.recue is None else e.ecrire(e.VIRRCU, self.recue)

    @property
    def code_retour(self) -> int:
        return 4 if self.rejets else 0


def _texte(noeud, chemin: str) -> str:
    valeur = noeud.findtext(chemin, default="", namespaces=NS)
    return valeur.strip()


def _reference(noeud, chemin: str) -> tuple[str, str]:
    """Référence du client et ses espaces de bord, à lui rendre (RG-19)."""
    return e.separer_bords(noeud.findtext(chemin, default="", namespaces=NS))


def _montant(texte: str) -> tuple[Decimal, str]:
    """Montant porté dans TRN-AMOUNT et indicateur TRN-AMT-FLAG."""
    valeur = Decimal(texte)
    decimales = len(texte.split(".", 1)[1]) if "." in texte else 0
    if decimales > 2:
        return Decimal(0), "D"
    if valeur > MONTANT_MAXI:
        return Decimal(0), "O"
    return valeur, " "


def _adresse(partie, prefixe: str) -> dict[str, str]:
    """Zones d'adresse de VIRTRN (préfixe TRN-DBTR ou TRN-CDTR) : le type (S, H,
    U ou espace) et tous les champs reçus, sans tri ni troncature. Le schéma
    garantit que chacun tient dans sa zone."""
    adresse = partie.find("p:PstlAdr", NS)
    if adresse is None:
        return {f"{prefixe}-{zone}": "" for _, zone in e.CHAMPS_ADRESSE} | {f"{prefixe}-ADR-TYP": " "}
    recus = {nom: iter(adresse.findall(f"p:{nom}", NS)) for nom, _ in e.CHAMPS_ADRESSE}
    zones = {}
    for nom, zone in e.CHAMPS_ADRESSE:  # AdrLine y figure deux fois : une zone par ligne
        noeud = next(recus[nom], None)
        zones[f"{prefixe}-{zone}"] = "" if noeud is None else (noeud.text or "").strip()
    a_lignes = adresse.find("p:AdrLine", NS) is not None
    type_adresse = ("H" if zones[f"{prefixe}-TOWN"] else "U") if a_lignes else "S"
    return zones | {f"{prefixe}-ADR-TYP": type_adresse}


def _date(texte: str) -> int:
    """Date xs:date en AAAAMMJJ. Le fuseau horaire facultatif (Z, +01:00) est
    ignoré : la date demandée est un jour de la banque. Une année hors des
    quatre chiffres devient le 31/12/9999, que RG-16 rejette (DT01)."""
    trouve = re.match(r"(\d{4})-(\d\d)-(\d\d)(?!\d)", texte)
    return int("".join(trouve.groups())) if trouve else 99991231


def _rejet_fichier(xml: bytes, code: str, regle: str, document=None) -> Conversion:
    """Rejet de tout le fichier. Le MsgId vient du document s'il est bien
    formé, sinon d'une recherche dans le texte brut."""
    if document is not None:
        noeud = next(document.iter("{*}MsgId"), None)
        msg_id = "" if noeud is None else "".join(noeud.itertext())
    else:
        trouve = re.search(rb"<(?:\w+:)?MsgId>([^<]*)</(?:\w+:)?MsgId>", re.sub(rb"(?s)<!--.*?-->", b"", xml))
        msg_id = html.unescape(trouve.group(1).decode("utf-8", "replace")) if trouve else ""
    msg_id, bords = e.separer_bords(msg_id)
    if len(msg_id) + sum(divmod(int(bords or 0), 100)) > 35:
        msg_id, bords = msg_id[:35].rstrip(" "), ""  # trop long pour le schéma : début seul
    return Conversion(rejets=[Rejet("F", code, regle, msg_id=msg_id, msg_bords=bords)])


def _controle_compte(codes: tuple[str, str], declare_nb: str, declare_total: str,
                     nb: int, total: Decimal) -> str | None:
    code_nombre, code_total = codes
    if int(declare_nb) != nb:
        return code_nombre
    if Decimal(declare_total) != total:
        return code_total
    return None


def convertir(xml: bytes, chemin_xsd: Path) -> Conversion:
    # RG-01 : bien formé, puis conforme au schéma EPC.
    # Commentaires et instructions de traitement sont retirés dès la lecture :
    # sinon ils coupent les valeurs (« 1<!-- -->00.00 » serait lu 1).
    try:
        document = etree.fromstring(xml, etree.XMLParser(
            resolve_entities=False, no_network=True, remove_comments=True, remove_pis=True))
    except etree.XMLSyntaxError:
        return _rejet_fichier(xml, "FF01", "RG-01")
    # Un message ISO 20022 n'a pas de DTD ; ses entités fausseraient les valeurs.
    if document.getroottree().docinfo.internalDTD is not None:
        return _rejet_fichier(xml, "FF01", "RG-01", document)
    schema = etree.XMLSchema(etree.parse(str(chemin_xsd)))
    if not schema.validate(document):
        return _rejet_fichier(xml, "FF01", "RG-01", document)

    initiation = document.find("p:CstmrCdtTrfInitn", NS)
    msg_id, msg_bords = _reference(initiation, "p:GrpHdr/p:MsgId")
    lots = initiation.findall("p:PmtInf", NS)
    # L'émetteur est le compte du premier lot reçu, même si ce lot est rejeté.
    montants = {tx: Decimal(_texte(tx, "p:Amt/p:InstdAmt"))
                for lot in lots for tx in lot.findall("p:CdtTrfTxInf", NS)}
    recue = {"RCU-MSG-ID": msg_id, "RCU-EMETTEUR": _texte(lots[0], "p:DbtrAcct/p:Id/p:IBAN"),
             "RCU-MSG-ID-BORDS": msg_bords, "RCU-NB-TX": len(montants),
             "RCU-MONTANT": sum(montants.values(), Decimal(0))}

    # RG-03, en-tête de groupe : tout le fichier.
    code = _controle_compte(CODES_REMISE, _texte(initiation, "p:GrpHdr/p:NbOfTxs"),
                            _texte(initiation, "p:GrpHdr/p:CtrlSum"),
                            len(montants), sum(montants.values(), Decimal(0)))
    if code:
        return Conversion(rejets=[Rejet("F", code, "RG-03", msg_id=msg_id, msg_bords=msg_bords,
                                        montant=sum(montants.values(), Decimal(0)),
                                        nb_tx=len(montants))], recue=recue)

    resultat, seq = Conversion(recue=recue), 0
    for lot in lots:
        transactions = lot.findall("p:CdtTrfTxInf", NS)
        pmtinf_id, pmtinf_bords = _reference(lot, "p:PmtInfId")
        total_lot = sum((montants[t] for t in transactions), Decimal(0))
        code = _controle_compte(CODES_LOT, _texte(lot, "p:NbOfTxs"), _texte(lot, "p:CtrlSum"),
                                len(transactions), total_lot)
        if code:  # RG-03, lot : le lot entier, les autres lots continuent.
            seq += len(transactions)
            resultat.rejets.append(Rejet("L", code, "RG-03", msg_id=msg_id, msg_bords=msg_bords,
                                         pmtinf_id=pmtinf_id, pmtinf_bords=pmtinf_bords,
                                         montant=total_lot, nb_tx=len(transactions)))
            continue
        nom_donneur = _texte(lot, "p:Dbtr/p:Nm")
        commun = _adresse(lot.find("p:Dbtr", NS), "TRN-DBTR") | {
            "TRN-MSG-ID": msg_id,
            "TRN-PMTINF-ID": pmtinf_id,
            "TRN-MSG-ID-BORDS": msg_bords,
            "TRN-PMTINF-ID-BORDS": pmtinf_bords,
            "TRN-PMT-MTD": _texte(lot, "p:PmtMtd"),
            "TRN-REQ-DATE": _date(_texte(lot, "p:ReqdExctnDt/p:Dt")),
            "TRN-DBTR-NAME": nom_donneur[:LONGUEUR_NOM],
            "TRN-DBTR-IBAN": _texte(lot, "p:DbtrAcct/p:Id/p:IBAN"),
            "TRN-DBTR-BIC": _texte(lot, "p:DbtrAgt/p:FinInstnId/p:BICFI"),
        }
        for tx in transactions:
            seq += 1
            e2e, e2e_bords = _reference(tx, "p:PmtId/p:EndToEndId")
            iban_benef = _texte(tx, "p:CdtrAcct/p:Id/p:IBAN")
            if (not _texte(tx, "p:CdtrAgt/p:FinInstnId/p:BICFI") and annuaire.iban_bien_forme(iban_benef)
                    and annuaire.bic_de(iban_benef) is None):  # RG-22
                resultat.rejets.append(Rejet("T", "RC04", "RG-22", msg_id=msg_id, msg_bords=msg_bords,
                                             pmtinf_id=pmtinf_id, pmtinf_bords=pmtinf_bords,
                                             seq=seq, e2e=e2e, e2e_bords=e2e_bords,
                                             montant=montants[tx], nb_tx=1))
                continue
            montant, indic = _montant(_texte(tx, "p:Amt/p:InstdAmt"))
            nom_benef = _texte(tx, "p:Cdtr/p:Nm")
            motifs = tx.findall("p:RmtInf/p:Ustrd", NS)
            drapeau_nom = ("D" if len(nom_donneur) > LONGUEUR_NOM else
                           "C" if len(nom_benef) > LONGUEUR_NOM else " ")
            resultat.transactions.append(commun | _adresse(tx.find("p:Cdtr", NS), "TRN-CDTR") | {
                "TRN-SEQ": seq,
                "TRN-SVC-LVL": _texte(tx, "p:PmtTpInf/p:SvcLvl/p:Cd") or _texte(lot, "p:PmtTpInf/p:SvcLvl/p:Cd"),
                "TRN-CHRG-BR": _texte(tx, "p:ChrgBr") or _texte(lot, "p:ChrgBr"),
                "TRN-E2E-ID": e2e,
                "TRN-E2E-ID-BORDS": e2e_bords,
                "TRN-CCY": tx.find("p:Amt/p:InstdAmt", NS).get("Ccy"),
                "TRN-AMOUNT": montant,
                "TRN-AMT-FLAG": indic,
                "TRN-CDTR-BIC": _texte(tx, "p:CdtrAgt/p:FinInstnId/p:BICFI"),
                "TRN-CDTR-NAME": nom_benef[:LONGUEUR_NOM],
                "TRN-CDTR-IBAN": _texte(tx, "p:CdtrAcct/p:Id/p:IBAN"),
                "TRN-RMT-USTRD": motifs[0].text.strip() if motifs else "",
                "TRN-RMT-COUNT": len(motifs),
                "TRN-NOM-FLAG": drapeau_nom,
                "TRN-ORIGINE": "R",
            })
    return resultat


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description="Convertit une remise pain.001.001.09 en VIRTRN.")
    analyseur.add_argument("--xsd", type=Path, required=True)
    analyseur.add_argument("remise", type=Path)
    analyseur.add_argument("virtrn", type=Path)
    analyseur.add_argument("virrej", type=Path)
    analyseur.add_argument("virrcu", type=Path)
    args = analyseur.parse_args(argv)
    try:
        xml = args.remise.read_bytes()
        resultat = convertir(xml, args.xsd)
        args.virtrn.write_bytes(b"".join(e.ecrire(e.VIRTRN, t) for t in resultat.transactions))
        args.virrej.write_bytes(b"".join(r.enregistrement() for r in resultat.rejets))
        args.virrcu.write_bytes(resultat.enregistrement_recue())
    except (OSError, ValueError, etree.LxmlError) as erreur:
        print(f"PGVIRADE - ERREUR TECHNIQUE : {erreur}", file=sys.stderr)
        return 12
    print(f"PGVIRADE - {len(resultat.transactions)} transaction(s), {len(resultat.rejets)} rejet(s)")
    return resultat.code_retour


if __name__ == "__main__":
    sys.exit(main())
