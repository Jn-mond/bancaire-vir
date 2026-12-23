"""Lot 5 : adresse complète, de la remise au pacs.008, et reprise de l'entrepôt.

VIRTRN porte toutes les zones d'adresse admises par l'EPC (ADR 0009). Aucune
ne doit être perdue, déplacée ou altérée, y compris pour un virement qui
passe par l'entrepôt. Un entrepôt au format des versions 0.4.x (610 octets)
est refusé par la chaîne, et converti par `virsepa.reprise`.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from lxml import etree

from conftest import RACINE
from jeu_essai import BENEF_DE, DONNEUR, IBAN_DONNEUR, XSD, J, lancer, remise, solde, tx
from virsepa import enregistrements as e
from virsepa import generateur, reprise, sorties
from virsepa.chaine import generation_courante, lire
from virsepa.generateur import Adresse, Lot, Remise
from virsepa.remise import convertir

P8 = {"p": "urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08"}
XSD_PACS008 = etree.XMLSchema(etree.parse(str(RACINE / "schemas/EPC115-06_2025_V1.0_pacs.008.001.08.xsd")))
SAMEDI, LUNDI = date(2026, 12, 5), date(2026, 12, 7)
TAILLES = {"Dept": 70, "SubDept": 70, "StrtNm": 70, "BldgNb": 16, "BldgNm": 35, "Flr": 70, "PstBx": 16,
           "Room": 70, "PstCd": 16, "TwnNm": 35, "TwnLctnNm": 35, "DstrctNm": 35, "CtrySubDvsn": 35}
JEU_EPC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789/-?:().,'+"


def adresse_de(valeurs: dict, lignes=()) -> Adresse:
    return Adresse("S", pays="FR", detail=dict(valeurs), lignes=list(lignes))


def pleine(lettre: str) -> dict:
    """Chaque zone remplie jusqu'à son dernier caractère, avec un début distinct."""
    return {nom: f"{lettre}{n:02d}".ljust(taille, lettre) for n, (nom, taille) in enumerate(TAILLES.items())}


def adresse_emise(document, partie: str) -> list[tuple[str, str]]:
    XSD_PACS008.assertValid(document)
    [noeud] = document.findall(f".//p:{partie}/p:PstlAdr", P8)
    return [(etree.QName(n).localname, n.text) for n in noeud]


def attendue(valeurs: dict, lignes=()) -> list[tuple[str, str]]:
    champs = [(nom, valeurs[nom]) for nom in TAILLES if nom in valeurs]  # ordre du schéma
    return [*champs, ("Ctry", "FR"), *(("AdrLine", ligne) for ligne in lignes)]


@pytest.mark.technique("format de VIRTRN comparé aux schémas de l'EPC")
def test_les_zones_couvrent_exactement_l_adresse_du_schema_epc():
    """Si l'EPC ajoute ou élargit un champ, ce test le dit."""
    xs = {"x": "http://www.w3.org/2001/XMLSchema"}
    zones = {z.nom: z.longueur for z in e.VIRTRN}
    for fichier in ("EPC132-08_2025_V1.0_pain.001.001.09", "EPC115-06_2025_V1.0_pacs.008.001.08"):
        schema = etree.parse(str(RACINE / f"schemas/{fichier}.xsd"))
        [adresse] = [t for t in schema.iterfind("x:complexType", xs) if t.get("name").startswith("PostalAddress24_")]
        champs = []
        for element in adresse.iterfind(".//x:sequence/x:element", xs):
            taille = 2 if element.get("type") == "CountryCode" else int(element.get("type")[3:5])
            champs += [(element.get("name"), taille)] * int(element.get("maxOccurs", "1"))
        for prefixe in ("TRN-DBTR", "TRN-CDTR"):
            assert [(nom, zones[f"{prefixe}-{zone}"]) for nom, zone in e.CHAMPS_ADRESSE] == champs


@pytest.mark.regle("RG-18")
@pytest.mark.parametrize("echeance", [J, SAMEDI])
def test_adresse_complete_du_client_a_la_place(etat, tmp_path, echeance):
    """Émis le jour même, ou après un passage par l'entrepôt."""
    donneur, beneficiaire = pleine("D"), pleine("B")
    lignes_d, lignes_b = ["1".ljust(70, "x"), "2".ljust(70, "y")], ["SEULE LIGNE"]
    cr = lancer(etat, tmp_path, remise(
        tx("E2E-0001", "100.00", adresse=adresse_de(beneficiaire, lignes_b)),
        adresse=adresse_de(donneur, lignes_d), date_execution=echeance))
    assert cr.code_retour == 0
    if echeance != J:
        assert cr.pacs008 is None
        cr = lancer(etat, tmp_path, None, jour=LUNDI, nom="lundi")
        assert cr.code_retour == 0
    document = etree.parse(str(cr.pacs008))
    assert adresse_emise(document, "Dbtr") == attendue(donneur, lignes_d)
    assert adresse_emise(document, "Cdtr") == attendue(beneficiaire, lignes_b)


valeurs_adresse = st.fixed_dictionaries({}, optional={
    nom: st.text(JEU_EPC, min_size=1, max_size=taille) for nom, taille in TAILLES.items()})


@pytest.mark.regle("RG-18")
@settings(max_examples=100, deadline=None)
@given(donneur=valeurs_adresse, beneficiaire=valeurs_adresse,
       lignes=st.lists(st.text(JEU_EPC, min_size=1, max_size=70), max_size=2))
def test_toute_adresse_est_rendue_a_l_identique(donneur, beneficiaire, lignes):
    xml = remise(tx("E2E-0001", "100.00", adresse=adresse_de(beneficiaire, lignes)), adresse=adresse_de(donneur))
    [virement] = convertir(xml, XSD).transactions
    relu = e.lire(e.VIRTRN, e.ecrire(e.VIRTRN, virement | {"TRN-DATE-EXEC": int(f"{J:%Y%m%d}")}))
    document = etree.fromstring(sorties.pacs008([relu], J, 2))
    assert adresse_emise(document, "Dbtr") == attendue(donneur)
    assert adresse_emise(document, "Cdtr") == attendue(beneficiaire, lignes)


@pytest.mark.regle("RG-12")
def test_caractere_interdit_dans_chaque_zone_d_adresse(etat, tmp_path):
    """Ce qui part à la place doit être du jeu EPC : chaque zone est contrôlée."""
    def fautive(nom):
        detail = {"TwnNm": "PARIS"} | ({nom: "RUE & CIE"} if nom in TAILLES else {})
        lignes = {"ligne1": ["RUE & CIE"], "ligne2": ["BON", "RUE & CIE"]}.get(nom, [])
        return adresse_de(detail, lignes)

    noms = [*TAILLES, "ligne1", "ligne2"]
    lots = [Lot(f"LOT-D-{nom}", J, DONNEUR, IBAN_DONNEUR, [tx(f"D-{nom}", "1.00")], bic_donneur="TRNVFRP0",
                adresse_donneur=fautive(nom)) for nom in noms]
    lots.append(Lot("LOT-B", J, DONNEUR, IBAN_DONNEUR,
                    [tx(f"B-{nom}", "1.00", adresse=fautive(nom)) for nom in noms] + [tx("BON", "1.00")],
                    bic_donneur="TRNVFRP0", adresse_donneur=adresse_de({"TwnNm": "PARIS"})))
    cr = lancer(etat, tmp_path, generateur.vers_xml(Remise("VIR-ADR", lots, DONNEUR)))
    assert [v["TRN-E2E-ID"] for v in cr.emis] == ["BON"]
    assert {(r["REJ-E2E-ID"], r["REJ-CODE-ISO"], r["REJ-REGLE"]) for r in cr.rejets} == {
        (f"{partie}-{nom}", "FF01", "RG-12") for partie in "DB" for nom in noms}


# --- Reprise d'un entrepôt au format 0.4.x -------------------------------------------

def vieillir(etat) -> bytes:
    """Remet l'entrepôt courant au format 0.4.x : 604 octets utiles, 6 blancs."""
    chemin = etat / generation_courante(etat) / "VIRATT.dat"
    octets, taille = chemin.read_bytes(), e.longueur(e.VIRTRN)
    anciens = b"".join(octets[i:i + 604] + b" " * 6 for i in range(0, len(octets), taille))
    chemin.write_bytes(anciens)
    return anciens


def entreposer(etat, tmp_path, nombre=2):
    adresse = Adresse("H", ville="STUTTGART", pays="DE", lignes=["KONIGSTRASSE 1"])
    cr = lancer(etat, tmp_path, remise(*(tx(f"E2E-{n:04d}", f"{n}.50", adresse=adresse)
                                         for n in range(1, nombre + 1)), date_execution=SAMEDI))
    assert len(cr.entreposes) == nombre


def contenu(etat) -> dict:
    return {str(p.relative_to(etat)): p.read_bytes() for p in etat.rglob("*") if p.is_file() and p.name != "VERROU"}


@pytest.mark.regle("RG-21")
@pytest.mark.parametrize("nombre", [2, 200])  # 200 x 610 = 61 x 2000 : la taille seule ne dit rien
def test_ancien_entrepot_refuse_par_la_chaine(etat, tmp_path, nombre):
    entreposer(etat, tmp_path, nombre)
    vieillir(etat)
    avant = contenu(etat)
    cr = lancer(etat, tmp_path, None, jour=LUNDI, nom="lundi")
    assert cr.code_retour == 12 and cr.generation is None
    assert contenu(etat) == avant
    assert "virsepa.reprise" in "\n".join(cr.journal)


@pytest.mark.regle("RG-21")
@pytest.mark.parametrize("nombre", [2, 200])
def test_reprise_puis_emission(etat, tmp_path, nombre):
    entreposer(etat, tmp_path, nombre)
    anciens = vieillir(etat)
    avant, source = contenu(etat), generation_courante(etat)
    assert reprise.main([str(etat)]) == 0
    cible = generation_courante(etat)
    assert int(cible[1:]) == int(source[1:]) + 1
    apres = contenu(etat)
    # L'ancienne génération est intacte, les autres fichiers sont copiés tels quels.
    assert {n: v for n, v in apres.items() if n in avant and n != "COURANT"} == {
        n: v for n, v in avant.items() if n != "COURANT"}
    for nom in ("VIRCPT", "VIRHIS", "VIRMSG", "VIRCAL", "VIRPRM"):
        assert apres[f"{cible}/{nom}.dat"] == avant[f"{source}/{nom}.dat"]
    taille = e.longueur(e.VIRTRN)
    nouveaux = apres[f"{cible}/VIRATT.dat"]
    assert len(nouveaux) == nombre * taille
    assert [nouveaux[i * taille:i * taille + 604] for i in range(nombre)] == [
        anciens[i * 610:i * 610 + 604] for i in range(nombre)]
    depart = solde(etat)
    cr = lancer(etat, tmp_path, None, jour=LUNDI, nom="lundi")
    total = sum((v["TRN-AMOUNT"] for v in cr.emis), Decimal(0))
    assert len(cr.emis) + len(cr.rejets) == nombre and cr.entreposes == []
    assert solde(etat) == depart - total
    ville = etree.parse(str(cr.pacs008)).findtext(".//p:Cdtr/p:PstlAdr/p:TwnNm", namespaces=P8)
    assert ville == "STUTTGART"


@pytest.mark.technique("outil de reprise de l'entrepôt au format 0.5.0")
def test_reprise_sans_objet_ne_change_rien(etat, tmp_path):
    avant = contenu(etat)
    assert reprise.main([str(etat)]) == 0  # entrepôt vide
    assert contenu(etat) == avant
    entreposer(etat, tmp_path)
    avant = contenu(etat)
    assert reprise.main([str(etat)]) == 0  # déjà au nouveau format : l'adresse reste
    assert contenu(etat) == avant


@pytest.mark.technique("outil de reprise de l'entrepôt au format 0.5.0")
@pytest.mark.parametrize("abimer", [
    lambda o: o[:-1],                                    # coupé
    lambda o: o[:595] + b"Z" + o[596:],                  # origine inconnue
    lambda o: o[:596] + b"20261399" + o[604:],           # date impossible
    lambda o: o[:287] + b"ABCDEFGHIJK" + o[298:],        # montant illisible
    lambda o: o[:604] + b"XXXXXX" + o[610:],             # réserve non vide : autre format
    lambda o: o[1:] + b" ",                              # décalé d'un octet
])
def test_reprise_refuse_un_entrepot_douteux(etat, tmp_path, abimer):
    entreposer(etat, tmp_path)
    octets = vieillir(etat)
    (etat / generation_courante(etat) / "VIRATT.dat").write_bytes(abimer(octets))
    avant = contenu(etat)
    assert reprise.main([str(etat)]) == 12
    assert contenu(etat) == avant


@pytest.mark.technique("outil de reprise de l'entrepôt au format 0.5.0")
def test_reprise_refusee_pendant_une_chaine(etat, tmp_path):
    import fcntl
    entreposer(etat, tmp_path)
    vieillir(etat)
    avant = contenu(etat)
    with open(etat / "VERROU", "w") as verrou:
        fcntl.flock(verrou, fcntl.LOCK_EX)
        assert reprise.main([str(etat)]) == 12
    assert contenu(etat) == avant


@pytest.mark.regle("RG-18")
def test_step070_refuse_les_emis_d_une_ancienne_version(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("E2E-0001", "100.00", BENEF_DE)))
    generation = etat / cr.generation
    [emis] = lire(generation / "VIREMI.dat", e.VIRTRN)
    ancien = e.ecrire(e.VIRTRN, emis)[:604] + b" " * 6
    (generation / "VIREMI.dat").write_bytes(ancien * 200)
    emission = sorties.emettre(generation, J, tmp_path / "relance")
    assert emission.code_retour == 12 and not (tmp_path / "relance").exists()
