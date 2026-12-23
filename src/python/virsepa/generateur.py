"""Générateur de remises de virements SEPA synthétiques (pain.001.001.09).

Les données sont inventées mais réalistes dans leur forme : raisons
sociales françaises, adresses structurées, IBAN au format du registre
SWIFT avec clé MOD 97-10 juste et, pour la France, clé RIB juste.
Aucune donnée de client réel. La génération est reproductible à graine
égale.

Usage :
    python -m virsepa.generateur --lots 3 --tx 50 --graine 1 remise.xml
"""

from __future__ import annotations

import argparse
import json
import random
import re
import string
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from importlib.resources import files
from pathlib import Path

from lxml import etree

from virsepa import annuaire
from virsepa import enregistrements as e

ESPACE_NOMS = "urn:iso:std:iso:20022:tech:xsd:pain.001.001.09"

# Conversion des lettres du numéro de compte pour la clé RIB (norme CFONB).
_LETTRES_RIB = {c: str(v) for v, cs in [(1, "AJ"), (2, "BKS"), (3, "CLT"), (4, "DMU"),
                                          (5, "ENV"), (6, "FOW"), (7, "GPX"), (8, "HQY"),
                                          (9, "IRZ")] for c in cs}


@dataclass
class Adresse:
    type: str  # S structurée, H hybride, U non structurée
    rue: str | None = None
    cp: str | None = None
    ville: str | None = None
    pays: str | None = None
    lignes: list[str] = field(default_factory=list)
    detail: dict[str, str] = field(default_factory=dict)  # autres champs, par nom XML


@dataclass
class Transaction:
    e2e: str
    montant: str
    iban: str
    nom: str
    bic: str | None = None
    adresse: Adresse | None = None
    motif: str | None = None
    svc_lvl: str | None = None
    chrg_br: str | None = None
    devise: str = "EUR"


@dataclass
class Lot:
    pmtinf_id: str
    date_execution: date
    nom_donneur: str
    iban_donneur: str
    transactions: list[Transaction]
    bic_donneur: str | None = None
    adresse_donneur: Adresse | None = None
    svc_lvl: str | None = "SEPA"
    chrg_br: str | None = "SLEV"
    nb_tx_declare: int | None = None
    total_declare: str | None = None

    def total(self) -> Decimal:
        return sum((Decimal(t.montant) for t in self.transactions), Decimal(0))


@dataclass
class Remise:
    msg_id: str
    lots: list[Lot]
    initiateur: str
    cre_dt_tm: str = "2026-12-02T08:30:00"
    nb_tx_declare: int | None = None
    total_declare: str | None = None


# --- IBAN --------------------------------------------------------------------

def cle_rib(banque: str, guichet: str, compte: str) -> str:
    """Clé RIB française : 97 - ((89 x banque + 15 x guichet + 3 x compte) mod 97)."""
    compte_num = "".join(_LETTRES_RIB.get(c, c) for c in compte.upper())
    reste = (89 * int(banque) + 15 * int(guichet) + 3 * int(compte_num)) % 97
    return f"{97 - reste:02d}"


def cle_iban(pays: str, bban: str) -> str:
    chiffres = "".join(str(int(c, 36)) for c in (bban + pays + "00").upper())
    return f"{98 - int(chiffres) % 97:02d}"


def iban_fr(rng: random.Random, banque: str | None = None) -> str:
    banque = banque or "".join(rng.choices(string.digits, k=5))
    guichet = "".join(rng.choices(string.digits, k=5))
    compte = "".join(rng.choices(string.digits, k=11))
    bban = banque + guichet + compte + cle_rib(banque, guichet, compte)
    return "FR" + cle_iban("FR", bban) + bban


_REGISTRE = json.loads(files("schwifty").joinpath("iban_registry/generated.json").read_text("utf-8"))
_TYPES = {"n": string.digits, "a": string.ascii_uppercase, "c": string.ascii_uppercase + string.digits}
# Banque de démonstration : elle tient les comptes des donneurs d'ordre.
BIC_BANQUE = "TRNVFRP0"
CODE_BANQUE_FR = "30004"


def iban_pays(pays: str, rng: random.Random) -> str:
    """IBAN d'un bénéficiaire, tenu par une banque de l'annuaire (RG-22) autre
    que la banque de démonstration : son BIC se déduit toujours."""
    banque = rng.choice([b for b in annuaire.banques(pays) if b.bic != BIC_BANQUE])
    if pays == "FR":
        return iban_fr(rng, banque.code)
    bban = list("".join("".join(rng.choices(_TYPES[t], k=int(n)))
                        for n, t in re.findall(r"(\d+)!([nac])", _REGISTRE[pays]["bban_spec"])))
    debut, fin = _REGISTRE[pays]["positions"]["bank_code"]
    bban[debut:fin] = banque.code
    bban = "".join(bban)
    return pays + cle_iban(pays, bban) + bban


# --- XML ---------------------------------------------------------------------

def _sous(parent, nom: str, texte: str | None = None, **attributs):
    element = etree.SubElement(parent, f"{{{ESPACE_NOMS}}}{nom}", **attributs)
    if texte is not None:
        element.text = texte
    return element


def _adresse(parent, adresse: Adresse | None) -> None:
    if adresse is None:
        return
    a = _sous(parent, "PstlAdr")
    valeurs = {"StrtNm": adresse.rue, "PstCd": adresse.cp, "TwnNm": adresse.ville,
               "Ctry": adresse.pays} | adresse.detail
    for nom, _ in e.CHAMPS_ADRESSE:
        if valeurs.get(nom):
            _sous(a, nom, valeurs[nom])
    for ligne in adresse.lignes:
        _sous(a, "AdrLine", ligne)


def _agent(parent, nom: str, bic: str | None) -> None:
    identification = _sous(_sous(parent, nom), "FinInstnId")
    if bic:
        _sous(identification, "BICFI", bic)


def vers_xml(remise: Remise) -> bytes:
    """Message pain.001.001.09 dans l'ordre exigé par le schéma."""
    nb_total = sum(len(lot.transactions) for lot in remise.lots)
    somme_totale = sum((lot.total() for lot in remise.lots), Decimal(0))
    document = etree.Element(f"{{{ESPACE_NOMS}}}Document", nsmap={None: ESPACE_NOMS})
    initiation = _sous(document, "CstmrCdtTrfInitn")
    entete = _sous(initiation, "GrpHdr")
    _sous(entete, "MsgId", remise.msg_id)
    _sous(entete, "CreDtTm", remise.cre_dt_tm)
    _sous(entete, "NbOfTxs", str(remise.nb_tx_declare if remise.nb_tx_declare is not None else nb_total))
    _sous(entete, "CtrlSum", remise.total_declare or str(somme_totale))
    _sous(_sous(entete, "InitgPty"), "Nm", remise.initiateur)
    for lot in remise.lots:
        p = _sous(initiation, "PmtInf")
        _sous(p, "PmtInfId", lot.pmtinf_id)
        _sous(p, "PmtMtd", "TRF")
        _sous(p, "NbOfTxs", str(lot.nb_tx_declare if lot.nb_tx_declare is not None else len(lot.transactions)))
        _sous(p, "CtrlSum", lot.total_declare or str(lot.total()))
        if lot.svc_lvl:
            _sous(_sous(_sous(p, "PmtTpInf"), "SvcLvl"), "Cd", lot.svc_lvl)
        _sous(_sous(p, "ReqdExctnDt"), "Dt", lot.date_execution.isoformat())
        donneur = _sous(p, "Dbtr")
        _sous(donneur, "Nm", lot.nom_donneur)
        _adresse(donneur, lot.adresse_donneur)
        _sous(_sous(_sous(p, "DbtrAcct"), "Id"), "IBAN", lot.iban_donneur)
        _agent(p, "DbtrAgt", lot.bic_donneur)
        if lot.chrg_br:
            _sous(p, "ChrgBr", lot.chrg_br)
        for tx in lot.transactions:
            t = _sous(p, "CdtTrfTxInf")
            _sous(_sous(t, "PmtId"), "EndToEndId", tx.e2e)
            if tx.svc_lvl:
                _sous(_sous(_sous(t, "PmtTpInf"), "SvcLvl"), "Cd", tx.svc_lvl)
            _sous(_sous(t, "Amt"), "InstdAmt", tx.montant, Ccy=tx.devise)
            if tx.chrg_br:
                _sous(t, "ChrgBr", tx.chrg_br)
            if tx.bic:
                _agent(t, "CdtrAgt", tx.bic)
            beneficiaire = _sous(t, "Cdtr")
            _sous(beneficiaire, "Nm", tx.nom)
            _adresse(beneficiaire, tx.adresse)
            _sous(_sous(_sous(t, "CdtrAcct"), "Id"), "IBAN", tx.iban)
            if tx.motif:
                _sous(_sous(t, "RmtInf"), "Ustrd", tx.motif)
    return etree.tostring(document, xml_declaration=True, encoding="UTF-8", pretty_print=True)


# --- Génération aléatoire reproductible ---------------------------------------

DONNEURS = [
    ("SAS MAISON VERDIER ET FILS", "12 RUE DES TANNEURS", "93420", "VILLEPINTE"),
    ("SARL TRANSPORTS BELLEC", "4 ZONE DE KERGOULOUET", "29200", "BREST"),
    ("SCI LES TERRASSES DE LA MARNE", "27 QUAI DE LA MARNE", "94340", "JOINVILLE-LE-PONT"),
    ("SAS ATELIERS ROUSSEL INDUSTRIE", "8 AVENUE DU GENERAL LECLERC", "69100", "VILLEURBANNE"),
]
BENEFICIAIRES = [
    ("SARL LES ATELIERS DU CANAL", "LYON", "FR"), ("DURAND CLAIRE", "CHELLES", "FR"),
    ("MULLER GMBH", "STUTTGART", "DE"), ("PEETERS JAN", "ANTWERPEN", "BE"),
    ("FERNANDEZ LOGISTICA SL", "ZARAGOZA", "ES"), ("ROSSI COSTRUZIONI SRL", "TORINO", "IT"),
    ("EURL BOULANGERIE LEMAIRE", "AMIENS", "FR"), ("MARTIN PAUL", "NANTES", "FR"),
    ("VAN DIJK HANDEL BV", "UTRECHT", "NL"), ("SAS GARAGE DU PONT NEUF", "TOULOUSE", "FR"),
]
MOTIFS = ["FACTURE {annee}-{n}", "LOYER {mois} {annee}", "SALAIRE {mois} {annee}",
          "ACOMPTE COMMANDE {n}", "REMBOURSEMENT NOTE DE FRAIS {n}"]
MOIS = ["JANVIER", "FEVRIER", "MARS", "AVRIL", "MAI", "JUIN", "JUILLET", "AOUT",
        "SEPTEMBRE", "OCTOBRE", "NOVEMBRE", "DECEMBRE"]


def generer(nb_lots: int, nb_tx: int, graine: int, date_base: date = date(2026, 12, 3)) -> Remise:
    rng = random.Random(graine)
    nom, rue, cp, ville = rng.choice(DONNEURS)
    iban_donneur = iban_fr(rng, CODE_BANQUE_FR)
    lots = []
    for i in range(1, nb_lots + 1):
        transactions = []
        for j in range(1, nb_tx + 1):
            nom_b, ville_b, pays_b = rng.choice(BENEFICIAIRES)
            centimes = rng.randint(1, 5_000_000)
            choix_adresse = rng.random()
            adresse = (None if choix_adresse < 0.4 else
                       Adresse("H", ville=ville_b, pays=pays_b, lignes=[f"{rng.randint(1, 120)} RUE PRINCIPALE"])
                       if choix_adresse < 0.7 else
                       Adresse("S", rue=f"{rng.randint(1, 120)} RUE PRINCIPALE",
                               cp="".join(rng.choices(string.digits, k=5)), ville=ville_b, pays=pays_b))
            transactions.append(Transaction(
                e2e=f"E2E-{graine:05d}-{i:02d}-{j:04d}",
                montant=f"{centimes // 100}.{centimes % 100:02d}",
                iban=iban_pays(pays_b, rng),
                nom=nom_b,
                adresse=adresse,
                motif=rng.choice(MOTIFS).format(annee=2026, n=rng.randint(1, 9999),
                                                mois=rng.choice(MOIS)) if rng.random() < 0.8 else None,
            ))
        lots.append(Lot(
            pmtinf_id=f"LOT-{graine:05d}-{i:02d}",
            date_execution=date_base + timedelta(days=rng.randint(0, 3)),
            nom_donneur=nom, iban_donneur=iban_donneur, bic_donneur=BIC_BANQUE,
            adresse_donneur=Adresse("S", rue=rue, cp=cp, ville=ville, pays="FR"),
            transactions=transactions,
        ))
    return Remise(msg_id=f"VIR-2026-{graine:06d}", lots=lots, initiateur=nom)


if __name__ == "__main__":
    analyseur = argparse.ArgumentParser(description="Génère une remise pain.001.001.09 synthétique.")
    analyseur.add_argument("--lots", type=int, default=2)
    analyseur.add_argument("--tx", type=int, default=10)
    analyseur.add_argument("--graine", type=int, default=1)
    analyseur.add_argument("sortie", type=Path)
    args = analyseur.parse_args()
    args.sortie.write_bytes(vers_xml(generer(args.lots, args.tx, args.graine)))
    print(f"{args.sortie} : {args.lots} lot(s) de {args.tx} virement(s)")
