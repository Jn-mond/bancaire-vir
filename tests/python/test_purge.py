"""Purge de l'historique (RG-14, RG-20, ADR 0011).

PGVIRPUR sépare l'historique : ce qui sert encore à la recherche des doublons
reste dans VIRHIS, le reste part dans l'archive VIRHISA de la génération du
jour. PGVIRBCL vérifie qu'aucun virement ne s'est perdu ni n'a changé.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from conftest import RACINE
from jeu_essai import IBAN_DONNEUR, J, etat_initial, lancer, motifs, remise, solde, tx
from virsepa import enregistrements as e
from virsepa.chaine import generation_courante, lire

JOUR_30, JOUR_33 = date(2027, 1, 1), date(2027, 1, 4)  # âges d'un virement du 02/12/2026


def historique(etat) -> list[str]:
    return [h["HIS-E2E-ID"] for h in lire(etat / generation_courante(etat) / "VIRHIS.dat", e.VIRHIS)]


def archive(etat) -> bytes:
    return b"".join(f.read_bytes() for f in sorted(etat.glob("G*/VIRHISA.dat")))


def references(octets: bytes) -> list[str]:
    taille = e.longueur(e.VIRHIS)
    return [e.lire(e.VIRHIS, octets[i:i + taille])["HIS-E2E-ID"] for i in range(0, len(octets), taille)]


# --- Dans la chaîne ---------------------------------------------------------------

@pytest.mark.regle("RG-14")
def test_un_virement_reste_30_jours_puis_part_en_archive(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("E1", "100.00")))
    ancien = (etat / "G0002" / "VIRHIS.dat").read_bytes()

    # 30e jour : encore dans l'historique, son double est refusé.
    cr = lancer(etat, tmp_path, remise(tx("E1", "100.00"), msg_id="M30"), jour=JOUR_30, nom="a30")
    assert motifs(cr) == [("T", "AM05", "RG-14")]
    assert historique(etat) == ["E1"] and archive(etat) == b""

    # Au-delà : archivé à l'octet près, et la recherche ne le voit plus.
    cr = lancer(etat, tmp_path, remise(tx("E1", "100.00"), msg_id="M33"), jour=JOUR_33, nom="a33")
    assert cr.rejets == [] and len(cr.emis) == 1
    assert archive(etat) == ancien
    assert (etat / cr.generation / "VIRHIS.dat").read_bytes() != ancien
    assert historique(etat) == ["E1"]
    assert cr.bouclage["archives"] == (1, Decimal("100.00"))

    # Le lendemain, rien à archiver une seconde fois.
    cr = lancer(etat, tmp_path, None, jour=JOUR_33 + timedelta(days=1), nom="a34")
    assert (etat / cr.generation / "VIRHISA.dat").read_bytes() == b""
    assert archive(etat) == ancien


@pytest.mark.regle("RG-21")
def test_coupure_avant_validation_n_archive_rien(etat, tmp_path):
    lancer(etat, tmp_path, remise(tx("E1", "100.00")))
    lancer(etat, tmp_path, None, jour=JOUR_33, nom="coupe", arret_avant="STEP060")
    assert historique(etat) == ["E1"] and archive(etat) == b""
    lancer(etat, tmp_path, None, jour=JOUR_33, nom="relance")
    assert historique(etat) == [] and references(archive(etat)) == ["E1"]


@pytest.mark.regle("RG-14", "RG-21")
def test_date_de_traitement_dans_le_passe_refusee(etat, tmp_path):
    """Après une purge, un passage daté d'avant ne verrait plus le virement
    archivé : son double serait payé."""
    lancer(etat, tmp_path, remise(tx("E1", "100.00")))
    lancer(etat, tmp_path, None, jour=JOUR_33, nom="purge")
    courante = generation_courante(etat)
    cr = lancer(etat, tmp_path, remise(tx("E1", "100.00"), msg_id="M2"), jour=JOUR_30, nom="passe")
    assert cr.code_retour == 12 and cr.generation is None
    assert any("04/01/2027" in ligne for ligne in cr.journal), cr.journal
    assert generation_courante(etat) == courante and solde(etat) == Decimal("9900.00")
    # Un second passage le même jour reste permis.
    assert lancer(etat, tmp_path, None, jour=JOUR_33, nom="encore").code_retour == 0


@pytest.mark.regle("RG-16", "RG-21")
@pytest.mark.parametrize("jour, accepte", [
    (date(2026, 10, 31), False), (date(2026, 11, 1), True),     # premier jour du calendrier
    (date(2028, 12, 31), True), (date(2029, 1, 1), False),      # dernier jour
    (date(2062, 12, 3), False),
])
def test_date_de_traitement_hors_du_calendrier_refusee(etat, tmp_path, jour, accepte):
    """Année mal saisie, sans remise ce jour-là : tout l'historique partirait
    en archive, puis les vraies dates seraient refusées."""
    cr = lancer(etat, tmp_path, None, jour=jour)
    if accepte:
        assert cr.code_retour == 0 and cr.generation == "G0002"
    else:
        assert cr.etapes["STEP030"] == 12 and cr.generation is None
        assert any("HORS CALENDRIER" in ligne for ligne in cr.journal), cr.journal


@pytest.mark.regle("RG-14", "RG-20")
@settings(max_examples=15, deadline=None)
@given(st.lists(st.tuples(st.integers(0, 25), st.integers(0, 3)), min_size=4, max_size=9))
def test_rien_ne_se_perd_en_plusieurs_mois(passages):
    """Historique et archives réunis redonnent, dans l'ordre, tous les
    virements imputés ; l'historique ne garde que les 30 derniers jours."""
    with tempfile.TemporaryDirectory() as dossier:
        travail = Path(dossier)
        etat, jour, imputes = etat_initial(travail / "etat"), J, []
        for n, (ecart, nombre) in enumerate(passages):
            jour += timedelta(days=ecart)
            xml = remise(*(tx(f"E{n}-{k}", "1.00") for k in range(nombre)), msg_id=f"M{n}",
                         date_execution=J) if nombre else None
            cr = lancer(etat, travail, xml, jour=jour, nom=f"p{n}")
            # 4 : virement reçu un jour fermé et réglé plus tard (alerte RETARD).
            assert cr.code_retour in (0, 4) and cr.rejets == [], cr.journal
            imputes += [(jour, v["TRN-E2E-ID"]) for v in cr.emis]
            assert references(archive(etat)) + historique(etat) == [ref for _, ref in imputes]
            assert historique(etat) == [ref for le, ref in imputes if (jour - le).days <= 30]


# --- PGVIRPUR et PGVIRBCL seuls ---------------------------------------------------------

def virement(ref: str, jour: int) -> dict:
    return {"HIS-DATE-TRT": jour, "HIS-MSG-ID": "M", "HIS-E2E-ID": ref, "HIS-DBTR-IBAN": IBAN_DONNEUR,
            "HIS-CDTR-IBAN": "BE68539007547034", "HIS-MONTANT": Decimal("1.00"),
            "HIS-SOLDE-AVANT": Decimal("2.00"), "HIS-SOLDE-APRES": Decimal("1.00"), "HIS-DATE-EXEC": jour}


@pytest.fixture
def purger(tmp_path):
    def lancer_virpur(anciens: list[dict], du_jour: list[dict], jour: int, duree=30):
        fichiers = {dd: tmp_path / f"{dd}.dat" for dd in
                    ("VIRPRM", "VIRHIS", "VIRHISJ", "VIRHISN", "VIRHISA")}
        fichiers["VIRPRM"].write_bytes(e.ecrire(e.VIRPRM, {
            "PRM-DATE-TRT": jour, "PRM-FIN-ADR-NS": 0, "PRM-DUREE-MSG": 30,
            "PRM-DUREE-DOUBLON": duree, "PRM-HORIZON": 365}))
        for dd, lignes in (("VIRHIS", anciens), ("VIRHISJ", du_jour)):
            fichiers[dd].write_bytes(b"".join(e.ecrire(e.VIRHIS, v) for v in lignes))
        env = dict(os.environ, COB_LIBRARY_PATH=str(RACINE / "build"),
                   **{f"DD_{dd}": str(chemin) for dd, chemin in fichiers.items()})
        r = subprocess.run([str(RACINE / "build/PGVIRPUR")], env=env, capture_output=True, text=True)
        return (r.returncode, r.stdout + r.stderr, references(fichiers["VIRHISN"].read_bytes()),
                references(fichiers["VIRHISA"].read_bytes()))
    return lancer_virpur


@pytest.mark.regle("RG-14")
@pytest.mark.parametrize("duree, gardes, archives", [
    (30, ["A30", "A29", "J"], ["A31"]),
    (0, ["J"], ["A31", "A30", "A29"]),
    (31, ["A31", "A30", "A29", "J"], []),
])
def test_limite_exacte_a_cheval_sur_un_29_fevrier(purger, duree, gardes, archives):
    # Du 01/02/2028 (année bissextile) au 03/03/2028 : 31 jours.
    anciens = [virement("A31", 20280201), virement("A30", 20280202), virement("A29", 20280203)]
    code, journal, reste, sorti = purger(anciens, [virement("J", 20280303)], 20280303, duree)
    assert code == 0, journal
    assert (reste, sorti) == (gardes, archives)


@pytest.mark.regle("RG-14")
def test_historique_posterieur_a_la_date_de_traitement(purger):
    code, journal, *_ = purger([virement("A", 20261203)], [], 20261202)
    assert code == 12 and "POSTERIEUR" in journal, journal
