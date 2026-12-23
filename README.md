# BANCAIRE-VIR — Chaîne batch de virements SEPA (COBOL et ISO 20022)

Projet personnel de démonstration de TRINOVA Consulting, sur données entièrement synthétiques. Ce n'est pas une solution prête pour la production.

La chaîne joue le rôle de la banque du donneur d'ordre : elle reçoit une remise de virements SEPA au format ISO 20022 (pain.001.001.09), applique les règles du dispositif EPC en vigueur, impute les virements acceptés, les émet vers le système de compensation (pacs.008.001.08) et rend compte des rejets au client (pain.002.001.10). Chaque règle de gestion est rattachée à son texte officiel et à ses tests.

## État d'avancement

| Lot | Contenu | État |
| --- | --- | --- |
| 0 | [Dossier de spécifications](docs/SPECIFICATION.md) (22 règles sourcées) | Version 2.0, à jour de la 0.5.2 |
| 1 | Socle, contrôles unitaires | Terminé : IBAN, BIC, montant, jeu de caractères |
| 2 | Adaptateur d'entrée pain.001 | Terminé : schéma EPC, nombre et total déclarés, conversion en VIRTRN |
| 3 | Moteur COBOL PGVIRCTL, PGVIRIMP, PGVIRBCL et chaîne de nuit | Terminé : 19 règles livrées sur 21, reprise sans double débit, bouclage |
| 4 | Sorties pain.002 et pacs.008 | Terminé : comptes rendus des seuls rejets, émission réglée à la date d'exécution, BIC déduit de l'IBAN ; 22 règles livrées sur 22 |
| 5 | Adresse complète, remises retenues dès leur réception, purge de l'historique avec archivage | Terminé : reprise des versions 0.4.x, bouclage étendu à la purge, 22 règles sur 22 ([rapport](docs/rapports/RAPPORT_LOT5.md)) |

## Méthode

1. **Spécifier** : chaque règle RG-xx est décrite et sourcée dans le [dossier de spécifications](docs/SPECIFICATION.md), puis listée dans `specs/regles.csv`.
2. **Écrire le test d'abord** : cas unitaires COBOL, propriétés Hypothesis, scénarios Gherkin en français étiquetés `@RG-xx`.
3. **Coder** jusqu'au vert, puis remanier.
4. **Tracer** : `make trace` produit `docs/tracabilite.md` et échoue si une règle livrée n'a pas de test.
5. **Livrer** : branche, pull request relue avec CI verte, puis étiquette de version et release GitHub avec ses preuves ([processus de livraison](docs/CONTRIBUER.md), [journal des modifications](CHANGELOG.md)).

## Arborescence

```
src/batch/        programmes de la chaîne : PGVIRCTL (contrôle), PGVIRIMP (imputation),
                  PGVIRPUR (purge de l'historique), PGVIRBCL (bouclage)
src/cobol/        sous-programmes de contrôle : SPVIRIBA (IBAN), SPVIRBIC (BIC),
                  SPVIRMNT (montant), SPVIRCAR (jeu de caractères), SPVIRDAT (date)
src/copy/         copybooks : paramètres d'appel, table IBAN (CPVIRIBT),
                  enregistrements (CPVIRTRN, CPVIRREJ, CPVIRCPT, CPVIRHIS, CPVIRMSG,
                  CPVIRRCU, CPVIRCAL, CPVIRPRM), tous générés
src/python/       paquet virsepa : adaptateurs ISO 20022 d'entrée (remise) et de
                  sortie (sorties), annuaire des banques, orchestration de la
                  chaîne, calendrier T2, générateur de remises, reprise de
                  l'entrepôt des versions 0.4.x
data/ref/         annuaire synthétique des banques VIRBQE (IBAN -> BIC, RG-22)
jcl/              JCL de référence pour z/OS (non exécutés) : chaîne VIRJ0100,
                  reprise de l'entrepôt VIRJ0090
schemas/          schémas XSD de l'EPC utilisés (voir SOURCE.md)
tests/cobol/      tests unitaires COBOL (préfixe UT), pilotes de test (PGVIRPIL, PGVIRLEC)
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

La commande génère une remise synthétique de 3 lots et 60 virements (`build/remise.xml`), la valide contre le schéma de l'EPC et la convertit en 60 enregistrements de 2 000 octets (`build/VIRTRN.dat`).

## Démonstration de la chaîne de nuit

```bash
cd /mnt/c/Dev/VirementSepa
make chaine-demo
```

Une remise de 60 virements est reçue le mercredi 2 décembre 2026 ; la chaîne tourne ensuite chaque jour ouvrable T2 jusqu'au lundi 7 décembre. Chaque ligne donne le code retour du job, les virements émis, entreposés et rejetés, le solde du compte débité et la génération créée, puis les messages ISO 20022 produits :

```
02/12/2026 : RC  0  émis  0  entreposés 60  rejetés  0  solde   1450000.00  génération G0002
03/12/2026 : RC  0  émis 20  entreposés 40  rejetés  0  solde    965856.29  génération G0003
    message pacs008-20261203-G0003.xml
04/12/2026 : RC  0  émis 20  entreposés 20  rejetés  0  solde    392754.45  génération G0004
    message pacs008-20261204-G0004.xml
07/12/2026 : RC  4  émis 19  entreposés  0  rejetés  1  solde     17527.21  génération G0005
    rejet E2E-00039-02-0020 AM04 RG-15
    message pacs008-20261207-G0005.xml
    message pain002-20261207-G0005-0001.xml
```

Les fichiers de chaque journée restent dans `build/demo/<date>/`, ses messages dans `build/demo/<date>/sorties/`, et l'état permanent dans `build/demo/etat/G000n/`.

## La chaîne VIRJ0100

| Step | Programme | Rôle |
| --- | --- | --- |
| STEP010 | PGVIRADE (Python) | pain.001.001.09 → VIRTRN ; RG-01, RG-03, RG-22 |
| STEP020 | tri DFSORT émulé | Virements entreposés, puis remise du jour : les plus anciens passent d'abord (ADR 0012) |
| STEP030 | PGVIRCTL | Contrôles RG-02 à RG-17 ; vers l'imputation du jour ou l'entrepôt |
| STEP040 | PGVIRIMP | Compte tenu, statut, provision ; débit et historique |
| STEP045 | PGVIRPUR | Purge de l'historique : 30 jours gardés pour RG-14, le reste archivé dans `VIRHISA` (ADR 0011) |
| STEP050 | PGVIRBCL | Bouclage de la remise reçue, des virements, des comptes, de l'historique et de la purge (RC 16 si faux) |
| STEP060 | — | Nouvelle génération des fichiers permanents, seulement si tout est juste |
| STEP070 | PGVIRADS (Python) | pacs.008.001.08 des virements émis (RG-18) ; pain.002.001.10 par remise rejetée (RG-19) |

Codes retour : 0 normal, 4 rejets présents ou virement réglé en retard, 12 erreur technique, 16 bouclage faux. Tout autre code (programme planté) est traité comme 12 (ADR 0008). Après un incident avant STEP060, on relance le job entier : rien n'est imputé deux fois (ADR 0005). Une date de traitement antérieure au dernier passage est refusée (code 12). Après un incident dans STEP070, on relance cette étape seule : elle relit la génération du jour et redonne les mêmes messages (ADR 0007).

## Mise à jour depuis la version 0.5.0

Terminer la chaîne en cours, STEP070 compris, puis installer la nouvelle version. Il n'y a rien à convertir (ADR 0012).

## Mise à jour depuis une version 0.4.x

L'enregistrement VIRTRN a changé de longueur. Terminer la chaîne en cours avec l'ancienne version, installer la nouvelle, puis convertir une fois les virements entreposés (ADR 0009) :

```bash
PYTHONPATH=src/python python3 -m virsepa.reprise <dossier de l'état>
```

Au premier passage, les virements de plus de 30 jours quittent `VIRHIS` pour `VIRHISA`. Ne pas supprimer d'anciennes générations sans avoir mis leurs `VIRHISA` à l'abri (ADR 0011).

## Références

Les textes officiels (rulebook SCT 2025 de l'EPC, guides de mise en œuvre ISO 20022, registre IBAN SWIFT, règlements (UE) 260/2012 et 2024/886, Code monétaire et financier) sont listés avec leurs versions dans le [dossier de spécifications](docs/SPECIFICATION.md), section 2.

---
Jean Markenson Mondesir — TRINOVA Consulting
