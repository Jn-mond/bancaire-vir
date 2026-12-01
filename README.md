# BANCAIRE-VIR — Chaîne batch de virements SEPA (COBOL et ISO 20022)

Projet personnel de démonstration de TRINOVA Consulting, sur données entièrement synthétiques. Ce n'est pas une solution prête pour la production.

La chaîne joue le rôle de la banque du donneur d'ordre : elle reçoit une remise de virements SEPA au format ISO 20022 (pain.001.001.09), applique les règles du dispositif EPC en vigueur, impute les virements acceptés et rend compte des rejets (pain.002.001.10). Chaque règle de gestion est rattachée à son texte officiel et à ses tests.

## État d'avancement

| Lot | Contenu | État |
| --- | --- | --- |
| 0 | Dossier de spécifications (21 règles sourcées) | Validé (version 1.0) |
| 1 | Socle, contrôles unitaires | Terminé : IBAN, BIC, montant, jeu de caractères |
| 2 | Adaptateur d'entrée pain.001 | Terminé : schéma EPC, nombre et total déclarés, conversion en VIRTRN |
| 3 | Moteur COBOL VIRCTL et VIRIMP | À faire |
| 4 | Sorties pain.002 et pacs.008 | À faire |
| 5 | Documentation et publication | À faire |

## Méthode

1. **Spécifier** : chaque règle RG-xx est décrite et sourcée dans le dossier de spécifications, puis listée dans `specs/regles.csv`.
2. **Écrire le test d'abord** : cas unitaires COBOL, propriétés Hypothesis, scénarios Gherkin en français étiquetés `@RG-xx`.
3. **Coder** jusqu'au vert, puis remanier.
4. **Tracer** : `make trace` produit `docs/tracabilite.md` et échoue si une règle livrée n'a pas de test.

## Arborescence

```
src/cobol/        sous-programmes de contrôle : VIRIBAN (IBAN), VIRBIC (BIC),
                  VIRMNT (montant), VIRCAR (jeu de caractères)
src/copy/         copybooks : paramètres d'appel (suffixe L), table IBAN (VIRIBTB),
                  enregistrements VIRTRN et VIRREJ, tous trois générés
src/python/       adaptateurs ISO 20022 (paquet virsepa) et générateur de remises
schemas/          schémas XSD de l'EPC utilisés (voir SOURCE.md)
tests/cobol/      tests unitaires COBOL (suffixe UT), pilotes de test (VIRPILOT, VIRLECTD)
tests/python/     tests de propriétés (Hypothesis)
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

La commande génère une remise synthétique de 3 lots et 60 virements (`build/remise.xml`), la valide contre le schéma de l'EPC et la convertit en 60 enregistrements de 600 octets (`build/VIRTRN.dat`).

## Références

Les textes officiels (rulebook SCT 2025 de l'EPC, guides de mise en œuvre ISO 20022, registre IBAN SWIFT, règlements (UE) 260/2012 et 2024/886, Code monétaire et financier) sont listés avec leurs versions dans le dossier de spécifications, section 2.

---
Jean Markenson Mondesir — TRINOVA Consulting
