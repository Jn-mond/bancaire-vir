# BANCAIRE-VIR — Chaîne batch de virements SEPA (COBOL et ISO 20022)

Projet personnel de démonstration de TRINOVA Consulting, sur données entièrement synthétiques. Ce n'est pas une solution prête pour la production.

La chaîne joue le rôle de la banque du donneur d'ordre : elle reçoit une remise de virements SEPA au format ISO 20022 (pain.001.001.09), applique les règles du dispositif EPC en vigueur, impute les virements acceptés et rend compte des rejets (pain.002.001.10). Chaque règle de gestion est rattachée à son texte officiel et à ses tests.

## État d'avancement

| Lot | Contenu | État |
| --- | --- | --- |
| 0 | Dossier de spécifications (21 règles sourcées) | Validé (version 1.0) |
| 1 | Socle, contrôles unitaires | Terminé : IBAN, BIC, montant, jeu de caractères |
| 2 | Adaptateur d'entrée pain.001 | Terminé : schéma EPC, nombre et total déclarés, conversion en VIRTRN |
| 3 | Moteur COBOL VIRCTL, VIRIMP, VIRBCL et chaîne de nuit | Terminé : 19 règles livrées sur 21, reprise sans double débit, bouclage |
| 4 | Sorties pain.002 et pacs.008 | À faire |
| 5 | Documentation et publication | À faire |

## Méthode

1. **Spécifier** : chaque règle RG-xx est décrite et sourcée dans le dossier de spécifications, puis listée dans `specs/regles.csv`.
2. **Écrire le test d'abord** : cas unitaires COBOL, propriétés Hypothesis, scénarios Gherkin en français étiquetés `@RG-xx`.
3. **Coder** jusqu'au vert, puis remanier.
4. **Tracer** : `make trace` produit `docs/tracabilite.md` et échoue si une règle livrée n'a pas de test.
5. **Livrer** : branche, pull request relue avec CI verte, puis étiquette de version et release GitHub avec ses preuves ([processus de livraison](docs/CONTRIBUER.md), [journal des modifications](CHANGELOG.md)).

## Arborescence

```
src/batch/        programmes de la chaîne : VIRCTL (contrôle), VIRIMP (imputation),
                  VIRBCL (bouclage)
src/cobol/        sous-programmes de contrôle : VIRIBAN (IBAN), VIRBIC (BIC),
                  VIRMNT (montant), VIRCAR (jeu de caractères)
src/copy/         copybooks : paramètres d'appel (suffixe L), table IBAN (VIRIBTB),
                  enregistrements (VIRTRN, VIRREJ, VIRCPT, VIRHIS, VIRMSG, VIRCAL,
                  VIRPRM), tous générés
src/python/       paquet virsepa : adaptateur ISO 20022, orchestration de la chaîne,
                  calendrier T2, générateur de remises
jcl/              JCL de référence du job VIRJ0100 pour z/OS (non exécuté)
schemas/          schémas XSD de l'EPC utilisés (voir SOURCE.md)
tests/cobol/      tests unitaires COBOL (suffixe UT), pilotes de test (VIRPILOT, VIRLECTD)
tests/python/     tests de la chaîne, tests de propriétés (Hypothesis)
specs/            règles (regles.csv) et scénarios Gherkin
tools/            génération de la table IBAN, matrice de traçabilité
docs/adr/         décisions d'architecture
docs/rapports/    rapports de tests par lot
```

## Lancer les tests

Sous WSL (Ubuntu), le projet étant dans `C:\Dev\VirementSepa` :

```bash
cd /mnt/c/Dev/VirementSepa
sudo apt-get install -y gnucobol3 make python3-pip
pip install -r requirements-dev.txt
make ci
```

Avec Docker Desktop, depuis PowerShell :

```powershell
cd C:\Dev\VirementSepa
docker build -t bancaire-vir .
docker run --rm bancaire-vir
```

Prérequis hors conteneur : GnuCOBOL 3.x (`cobc`), Python 3.12 ou plus, make.

## Démonstration de l'adaptateur d'entrée

Sous WSL ou dans le conteneur, depuis la racine du dépôt :

```bash
cd /mnt/c/Dev/VirementSepa
make remise-demo
```

La commande génère une remise synthétique de 3 lots et 60 virements (`build/remise.xml`), la valide contre le schéma de l'EPC et la convertit en 60 enregistrements de 610 octets (`build/VIRTRN.dat`).

## Démonstration de la chaîne de nuit

```bash
cd /mnt/c/Dev/VirementSepa
make chaine-demo
```

Une remise de 60 virements est reçue le mercredi 2 décembre 2026 ; la chaîne tourne ensuite chaque jour ouvrable T2 jusqu'au lundi 7 décembre. Chaque ligne donne le code retour du job, les virements émis, entreposés et rejetés, le solde du compte débité et la génération créée :

```
02/12/2026 : RC  0  émis  0  entreposés 60  rejetés  0  solde   1450000.00  génération G0002
03/12/2026 : RC  0  émis 40  entreposés 20  rejetés  0  solde    570791.40  génération G0003
04/12/2026 : RC  0  émis  0  entreposés 20  rejetés  0  solde    570791.40  génération G0004
07/12/2026 : RC  4  émis 19  entreposés  0  rejetés  1  solde     24964.01  génération G0005
    rejet E2E-00001-03-0020 AM04 RG-15
```

Les fichiers de chaque journée restent dans `build/demo/<date>/` et l'état permanent dans `build/demo/etat/G000n/`.

## La chaîne VIRJ0100

| Step | Programme | Rôle |
| --- | --- | --- |
| STEP010 | VIRADPIN (Python) | pain.001.001.09 → VIRTRN ; RG-01, RG-03 |
| STEP020 | tri DFSORT émulé | Remise du jour + virements entreposés arrivés à échéance |
| STEP030 | VIRCTL | Contrôles RG-02 à RG-17 ; vers l'imputation du jour ou l'entrepôt |
| STEP040 | VIRIMP | Compte tenu, statut, provision ; débit et historique |
| STEP050 | VIRBCL | Bouclage en nombre et en montant (RC 16 si faux) |
| STEP060 | — | Nouvelle génération des fichiers permanents, seulement si tout est juste |

Codes retour : 0 normal, 4 rejets présents, 12 erreur technique, 16 bouclage faux. Après un incident, on relance le job entier : rien n'est imputé deux fois (ADR 0005).

## Références

Les textes officiels (rulebook SCT 2025 de l'EPC, guides de mise en œuvre ISO 20022, registre IBAN SWIFT, règlements (UE) 260/2012 et 2024/886, Code monétaire et financier) sont listés avec leurs versions dans le dossier de spécifications, section 2.

---
Jean Markenson Mondesir — TRINOVA Consulting
