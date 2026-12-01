# Rapport de tests — Lot 1, premier incrément (module VIRIBAN)

- Date d'exécution : 01/12/2026
- Environnement : Ubuntu 24.04, GnuCOBOL 3.1.2 (`-std=ibm-strict -Wall`), Python 3.13
- Statut du lot 1 : en cours. Livré : RG-07 ; en cours : RG-08 (volet format fait, compte tenu par la banque au lot 3). Restent RG-06, RG-10, RG-12.

## Exécution sur le poste de Breda

Le 02/12/2026, `make ci` a été lancé sur le poste Windows de Breda. Résultat identique à celui de l'environnement de construction : tests unitaires COBOL réussis (sinon `make` se serait arrêté), 4 tests de propriétés réussis, 13 scénarios et 33 étapes Gherkin réussis, matrice de traçabilité sans erreur.

## Cycle TDD suivi

| Étape | Ce qui a été fait | Résultat |
| --- | --- | --- |
| Rouge | 17 cas écrits dans `tests/cobol/VIRIBUT.cbl` contre un squelette de VIRIBAN qui ne contrôle rien | 0 réussi, 17 échecs |
| Vert | Écriture des contrôles : longueur utile, pays, longueur du pays, chiffres de contrôle, structure BBAN, clé MOD 97-10 | 17 réussis, 0 échec |
| Remanier | Suppression d'un calcul signalé par le compilateur (`-Warithmetic-osvs`), règle `.DELETE_ON_ERROR` dans le Makefile | 17 réussis, zéro avertissement COBOL |

## Résultats

| Famille | Outil | Résultat |
| --- | --- | --- |
| Tests unitaires COBOL | `build/VIRIBUT` | 17 cas réussis sur 17 |
| Tests de propriétés | pytest 9.1 + Hypothesis | 4 tests réussis ; jusqu'à 300 exemples générés par propriété |
| Scénarios Gherkin | behave 1.3, en français | 13 scénarios et 33 étapes réussis |
| Traçabilité | `tools/tracabilite.py` | 21 règles au référentiel ; RG-07 et RG-08 couvertes par les trois familles |

## Propriétés vérifiées

1. Tout IBAN construit selon le registre de son pays, avec une clé MOD 97-10 juste, est accepté par VIRIBAN et par la bibliothèque de référence schwifty.
2. Toute substitution d'un seul caractère dans un IBAN valide est rejetée avec le code AC01.
3. Sur des chaînes quelconques, VIRIBAN et schwifty rendent le même verdict, sauf pour les espaces, que schwifty retire et que VIRIBAN refuse (format électronique exigé).

## Décisions prises pendant l'incrément

- Les minuscules sont admises dans les segments de type `c` du BBAN, comme le permet le motif du schéma ISO 20022 ; la clé est calculée après passage en majuscules. Le code pays doit être en majuscules.
- Un IBAN dont les chiffres de contrôle valent 00 est refusé par le calcul de clé (reste différent de 1).

## Écarts et points non vérifiés

- La construction Docker et le workflow GitHub Actions sont écrits mais n'ont pas encore tourné : l'environnement de construction n'avait pas accès à Docker Hub. Premier passage à vérifier lors du premier envoi sur GitHub.
- cobol-check (Open Mainframe Project), prévu au dossier pour les tests unitaires, n'a pas pu être exécuté dans l'environnement de construction. Les tests unitaires tournent avec un programme de test COBOL natif (VIRIBUT). L'adoption de cobol-check reste à tester sur le poste de Breda.
- Compilation sous Visual COBOL : à faire sur le poste de Breda.
