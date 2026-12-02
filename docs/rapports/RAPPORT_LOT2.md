# Rapport de tests — Lot 2 : adaptateur d'entrée

- Date d'exécution : 02/12/2026
- Environnement de construction : Ubuntu 24.04, GnuCOBOL 3.1.2, Python 3.13, lxml 6.1
- Statut du lot : **terminé**. Règles livrées : RG-01, RG-03 ; RG-04, RG-11 et RG-13 assurées par le schéma EPC (ADR 0004).

## Composants livrés

| Composant | Rôle |
| --- | --- |
| `virsepa.enregistrements` | Définition unique des enregistrements VIRTRN (600 octets) et VIRREJ (150 octets) ; génère les copybooks |
| `virsepa.remise` (VIRADPIN) | Remise pain.001.001.09 -> VIRTRN + VIRREJ ; RG-01 et RG-03 ; code retour 0, 4 ou 12 |
| `virsepa.generateur` | Remises synthétiques reproductibles : raisons sociales inventées, IBAN à clé juste, clé RIB juste pour la France |
| `src/copy/VIRTRN.cpy`, `VIRREJ.cpy` | Copybooks générés ; l'intégration continue vérifie qu'ils sont à jour |
| `tests/cobol/VIRLECTD.cbl` | Pilote COBOL qui relit le fichier VIRTRN produit par Python |

## Cycle TDD suivi

| Étape | Résultat |
| --- | --- |
| Rouge | Tests écrits d'abord (dispositions, générateur, adaptateur) : les trois fichiers échouent, le paquet `virsepa` n'existant pas |
| Vert, premier passage | 32 tests réussis, 7 en échec |
| Analyse des échecs | 1 erreur dans un test (mauvais argument remplacé). Les 6 autres supposaient que des montants ou noms hors bornes passent le schéma et soient signalés transaction par transaction ; or le schéma EPC les rejette dès la réception. Décision consignée dans l'ADR 0004, tests réécrits en conséquence |
| Vert | 46 tests Python réussis |

## Résultats

| Famille | Résultat |
| --- | --- |
| Tests unitaires COBOL (lot 1, non-régression) | 55 cas réussis sur 55 |
| Tests Python (propriétés, adaptateur, dispositions, générateur) | 46 réussis |
| Scénarios Gherkin | 5 fonctionnalités, 43 scénarios, 118 étapes réussis |
| Traçabilité | 21 règles au référentiel, 9 livrées, aucune sans test |
| Démonstration `make remise-demo` | Remise de 3 lots et 60 virements générée, validée et convertie : 60 enregistrements de 600 octets, aucun rejet |

## Vérifications marquantes

- **Aller-retour champ par champ** : sur des remises générées au hasard (Hypothesis), chaque enregistrement VIRTRN restitue exactement le lot, les IBAN, l'identifiant de bout en bout, le nom, le montant et le motif de la transaction source.
- **Python et COBOL lisent les mêmes positions** : le fichier écrit par Python est relu par un programme COBOL compilé avec le copybook généré, et chaque zone lue est comparée à la valeur d'origine.
- **Clé RIB** : la formule implémentée retrouve la clé 06 de l'exemple du registre SWIFT (FR14 2004 1010 0505 0001 3M02 606), lettre M comprise.
- **Totaux** : le total déclaré est comparé en valeur décimale exacte ; « 1339.9 » et « 1339.90 » sont égaux.

## Décisions prises pendant le lot

- Le contrôle du nombre et du total déclarés (RG-03) est fait par l'adaptateur, seul composant qui voit la remise entière avec ses montants exacts. Un écart dans un lot rejette ce lot (les autres continuent) ; un écart dans l'en-tête de groupe rejette tout le fichier.
- Validation contre le schéma EPC : voir l'ADR 0004.
- Encodage des enregistrements : un octet par caractère (Latin-1) ; un caractère hors Latin-1 devient l'octet X'1A', qui sera rejeté par le contrôle du jeu de caractères (RG-12) au lieu de passer altéré.
- Seuls les trois schémas utilisés sont versionnés (voir `schemas/SOURCE.md`).

## Points non vérifiés

- Les trois schémas EPC sont versionnés dans le dépôt. Avant de rendre le dépôt public, confirmer que leur diffusion est permise par les conditions de l'EPC.
- Workflow GitHub Actions : vérifié le 02/12/2026 (CI n° 1 réussi en 42 secondes sur l'envoi du lot 2, voir le rapport du lot 1).
