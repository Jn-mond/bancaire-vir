"""De la réception à la restitution : écarts trouvés en relisant la spécification.

Trois règles du dossier n'étaient pas entièrement tenues (ADR 0012) :

  RG-20  le bouclage commençait après l'adaptateur d'entrée : un virement perdu
         ou un montant changé à la lecture du fichier passait inaperçu ;
  RG-15  un virement entreposé passait après la remise du jour ;
  RG-19  une référence perdait ses espaces de début et de fin.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from lxml import etree

from jeu_essai import BENEF_BE, DONNEUR, IBAN_DONNEUR, J, etat_initial, lancer, motifs, remise, solde, tx
from virsepa import chaine, generateur
from virsepa import enregistrements as e
from virsepa.chaine import generation_courante
from virsepa.generateur import Lot, Remise

JEUDI, VENDREDI = date(2026, 12, 3), date(2026, 12, 4)
BANQUE_INCONNUE = "NL91ABNA0417164300"
VRAI_ADAPTATEUR = chaine.convertir


def textes(chemin, balise: str) -> list[str]:
    return [n.text for n in etree.parse(str(chemin)).iter(f"{{*}}{balise}")]


# --- RG-20 : rien ne se perd entre le fichier du client et la chaîne ---------------

def perdre_un_virement(c):
    c.transactions.pop()


def doubler_un_virement(c):
    c.transactions.append(c.transactions[0])


def ajouter_un_centime(c):
    c.transactions[0]["TRN-AMOUNT"] += Decimal("0.01")


def perdre_un_rejet(c):
    c.rejets.pop()


def changer_un_rejet(c):
    c.rejets[0].montant -= Decimal("0.01")


@pytest.mark.regle("RG-20")
@pytest.mark.parametrize("panne", [
    perdre_un_virement, doubler_un_virement, ajouter_un_centime, perdre_un_rejet, changer_un_rejet])
def test_panne_de_l_adaptateur_arrete_la_chaine(etat, tmp_path, monkeypatch, panne):
    xml = remise(tx("E1", "10.00"), tx("E2", "20.00", BENEF_BE), tx("E3", "30.00", BANQUE_INCONNUE))

    def en_panne(*arguments):
        conversion = VRAI_ADAPTATEUR(*arguments)
        panne(conversion)
        return conversion

    monkeypatch.setattr(chaine, "convertir", en_panne)
    cr = lancer(etat, tmp_path, xml)
    assert cr.etapes["STEP050"] == 16 and cr.generation is None, cr.journal
    assert generation_courante(etat) == "G0001" and solde(etat) == Decimal("10000.00")
    # L'adaptateur réparé, la même remise passe : l'incident n'a rien laissé.
    monkeypatch.setattr(chaine, "convertir", VRAI_ADAPTATEUR)
    cr = lancer(etat, tmp_path, xml, nom="relance")
    assert cr.code_retour == 4 and solde(etat) == Decimal("9970.00")


@pytest.mark.regle("RG-20", "RG-16")
@pytest.mark.parametrize("abimer", [
    lambda octets: octets[:-e.longueur(e.VIRTRN)],
    lambda octets: octets + octets[:e.longueur(e.VIRTRN)],
], ids=["virement perdu", "virement relu deux fois"])
def test_entrepot_mal_relu_arrete_la_chaine(etat, tmp_path, monkeypatch, abimer):
    lancer(etat, tmp_path, remise(tx("E1", "10.00"), tx("E2", "20.00"), date_execution=JEUDI))
    vraie = chaine.sorties_d_entrepot
    monkeypatch.setattr(chaine, "sorties_d_entrepot", lambda octets: abimer(vraie(octets)))
    cr = lancer(etat, tmp_path, None, jour=JEUDI, nom="jeudi")
    assert cr.etapes["STEP050"] == 16 and cr.generation is None, cr.journal
    assert solde(etat) == Decimal("10000.00")


@pytest.mark.regle("RG-20")
def test_totaux_de_reception(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("HIER", "5.00"), msg_id="M0", date_execution=JEUDI))
    cr = lancer(etat, tmp_path, remise(
        tx("E1", "10.00"), tx("E2", "20.00", BENEF_BE), tx("E3", "30.00", BANQUE_INCONNUE)),
        jour=JEUDI, nom="jeudi")
    assert cr.etapes["STEP050"] == 0, cr.journal
    assert cr.bouclage["recus"] == (3, Decimal("60.00"))
    assert cr.bouclage["ecartes"] == (1, Decimal("30.00"))
    assert cr.bouclage["veille"] == (1, Decimal("5.00"))
    assert cr.bouclage["entree"] == (3, Decimal("35.00"))


@pytest.mark.regle("RG-20", "RG-01", "RG-03")
@pytest.mark.parametrize("lot, attendu", [
    ({"nb_tx_declare": 9}, (2, Decimal("30.00"))),
    ({"total_declare": "9.00"}, (2, Decimal("30.00"))),
], ids=["nombre faux", "total faux"])
def test_remise_rejetee_en_entier_boucle(etat, tmp_path, lot, attendu):
    transactions = [tx("E1", "10.00"), tx("E2", "20.00")]
    xml = generateur.vers_xml(Remise("M1", [Lot("L1", J, DONNEUR, IBAN_DONNEUR, transactions,
                                                bic_donneur="TRNVFRP0", **lot)], DONNEUR))
    cr = lancer(etat, tmp_path, xml)
    assert cr.code_retour == 4 and cr.bouclage["recus"] == cr.bouclage["ecartes"] == attendu
    # Un fichier illisible ne porte ni nombre ni total sûrs : rien n'est reçu, rien n'entre.
    cr = lancer(etat, tmp_path, xml[:-20], nom="illisible")
    assert cr.code_retour == 4 and cr.bouclage["recus"] == cr.bouclage["ecartes"] == (0, Decimal(0))


# --- RG-15 : ordre de passage devant la provision -----------------------------------

@pytest.mark.regle("RG-15", "RG-16")
def test_un_virement_entrepose_passe_avant_la_remise_du_jour(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("ATTENTE", "8000.00"), msg_id="M1", date_execution=JEUDI))
    cr = lancer(etat, tmp_path, remise(tx("DU-JOUR", "5000.00"), msg_id="M2"), jour=JEUDI, nom="jeudi")
    assert [v["TRN-E2E-ID"] for v in cr.emis] == ["ATTENTE"]
    assert [(r["REJ-E2E-ID"], r["REJ-CODE-ISO"]) for r in cr.rejets] == [("DU-JOUR", "AM04")]
    assert solde(etat) == Decimal("2000.00")


@pytest.mark.regle("RG-15", "RG-16")
def test_le_premier_entrepose_est_le_premier_servi(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("PREMIER", "8000.00"), msg_id="M1", date_execution=VENDREDI))
    lancer(etat, tmp_path, remise(tx("SECOND", "5000.00"), msg_id="M2", date_execution=VENDREDI),
           jour=JEUDI, nom="jeudi")
    cr = lancer(etat, tmp_path, None, jour=VENDREDI, nom="vendredi")
    assert [v["TRN-E2E-ID"] for v in cr.emis] == ["PREMIER"]
    assert [r["REJ-E2E-ID"] for r in cr.rejets] == ["SECOND"]


# --- RG-19 : références rendues à l'identique ----------------------------------------

REFERENCES = ["  FACT 12", "FACT 12  ", " FACT  12 ", "FACT 12"]


@pytest.mark.regle("RG-19", "RG-18")
@pytest.mark.parametrize("reference", REFERENCES)
@pytest.mark.parametrize("entrepose", [False, True], ids=["du jour", "entreposé"])
def test_reference_du_client_a_l_identique(etat, tmp_path, reference, entrepose):
    xml = remise(tx(reference, "10.00"), tx(reference, "99999.00"), msg_id=reference,
                 date_execution=JEUDI if entrepose else J)
    cr = lancer(etat, tmp_path, xml)
    if entrepose:
        assert cr.emis == [] and cr.rejets == []
        cr = lancer(etat, tmp_path, None, jour=JEUDI, nom="jeudi")
    assert textes(cr.pacs008, "EndToEndId") == [reference]
    [rendu] = cr.pain002
    assert textes(rendu, "OrgnlEndToEndId") == [reference]
    assert textes(rendu, "OrgnlMsgId") == [reference]


@pytest.mark.regle("RG-19", "RG-02", "RG-03")
def test_references_des_rejets_de_lot_et_de_remise(etat, tmp_path):
    lots = [Lot(" L1 ", J, DONNEUR, IBAN_DONNEUR, [tx("E1", "10.00")], bic_donneur="TRNVFRP0", nb_tx_declare=9),
            Lot("L1", J, DONNEUR, IBAN_DONNEUR, [tx("E2", "99999.00")], bic_donneur="TRNVFRP0")]
    xml = generateur.vers_xml(Remise(" M1 ", lots, DONNEUR, nb_tx_declare=2))
    cr = lancer(etat, tmp_path, xml)
    [rendu] = cr.pain002
    assert textes(rendu, "OrgnlPmtInfId") == [" L1 ", "L1"] and textes(rendu, "OrgnlMsgId") == [" M1 "]
    cr = lancer(etat, tmp_path, xml, jour=JEUDI, nom="renvoi")
    assert ("F", "AM05", "RG-02") in motifs(cr)
    assert [textes(p, "OrgnlMsgId") for p in cr.pain002] == [[" M1 "]]


@pytest.mark.regle("RG-19", "RG-03")
def test_deux_lots_du_meme_nom_rendus_tous_les_deux(etat, tmp_path):
    """Un lot rejeté en entier cachait les rejets d'un lot homonyme."""
    lots = [Lot("L1", J, DONNEUR, IBAN_DONNEUR, [tx("E1", "10.00")], bic_donneur="TRNVFRP0", nb_tx_declare=9),
            Lot("L1", J, DONNEUR, IBAN_DONNEUR, [tx("E2", "20.00")], bic_donneur="TRNVFRP0", total_declare="1.00"),
            Lot("L1", J, DONNEUR, IBAN_DONNEUR, [tx("E3", "99999.00")], bic_donneur="TRNVFRP0")]
    cr = lancer(etat, tmp_path, generateur.vers_xml(Remise("M1", lots, DONNEUR)))
    [rendu] = cr.pain002
    assert textes(rendu, "OrgnlPmtInfId") == ["L1", "L1", "L1"]
    assert textes(rendu, "Cd") == ["AM18", "AM10", "AM04"]
    assert textes(rendu, "OrgnlEndToEndId") == ["E3"]


@pytest.mark.regle("RG-13", "RG-19")
def test_reference_faite_d_espaces(etat, tmp_path):
    cr = lancer(etat, tmp_path, remise(tx("   ", "10.00")))
    assert motifs(cr) == [("T", "FF01", "RG-13")]
    assert textes(cr.pain002[0], "OrgnlEndToEndId") == ["   "]


@pytest.mark.regle("RG-02", "RG-14")
def test_les_espaces_de_bord_ne_cachent_pas_un_doublon(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("FACT 12", "10.00"), msg_id="M1"))
    cr = lancer(etat, tmp_path, remise(tx("  FACT 12 ", "10.00"), msg_id="M2"), jour=JEUDI, nom="rg14")
    assert motifs(cr) == [("T", "AM05", "RG-14")]
    cr = lancer(etat, tmp_path, remise(tx("AUTRE", "10.00"), msg_id=" M1"), jour=JEUDI, nom="rg02")
    assert motifs(cr) == [("F", "AM05", "RG-02")]


@pytest.mark.regle("RG-19")
def test_mise_en_page_du_xml_retiree(etat, tmp_path):
    """Un retour à la ligne autour de la valeur vient de l'éditeur de XML."""
    xml = remise(tx("FACT 12", "10.00")).replace(b">FACT 12<", b">\n      FACT 12\n    <")
    cr = lancer(etat, tmp_path, xml)
    assert cr.code_retour == 0 and textes(cr.pacs008, "EndToEndId") == ["FACT 12"]


@pytest.mark.regle("RG-12", "RG-19")
@pytest.mark.parametrize("recu, rendu", [("FACTΩ12", "FACT?12"), ("\u00a0FACT 12", "?FACT 12")])
def test_caractere_hors_jeu_rejete_jamais_efface(etat, tmp_path, recu, rendu):
    """Le pain.002 est tenu au même jeu de caractères que la remise : un
    caractère interdit y devient « ? », à sa place."""
    cr = lancer(etat, tmp_path, remise(tx(recu, "10.00")))
    assert motifs(cr) == [("T", "FF01", "RG-12")]
    assert textes(cr.pain002[0], "OrgnlEndToEndId") == [rendu]


@pytest.mark.regle("RG-19", "RG-21")
def test_entrepot_de_la_version_0_5_0(tmp_path):
    """Un virement entreposé par la 0.5.0 a des blancs dans les nouvelles zones."""
    etat = etat_initial(tmp_path / "ancien")
    lancer(etat, tmp_path, remise(tx("FACT 12", "10.00"), date_execution=JEUDI))
    fichier = etat / generation_courante(etat) / "VIRATT.dat"
    octets = fichier.read_bytes()
    fichier.write_bytes(octets[:1964] + b" " * 36)
    cr = lancer(etat, tmp_path, None, jour=JEUDI, nom="jeudi")
    assert cr.code_retour == 0 and textes(cr.pacs008, "EndToEndId") == ["FACT 12"]


@pytest.mark.regle("RG-19")
@pytest.mark.parametrize("bords", ["0X01", "12", "9999"])
def test_bords_abimes_refuses(bords):
    with pytest.raises(ValueError, match="bords"):
        e.rendre_bords("FACT 12", bords)
