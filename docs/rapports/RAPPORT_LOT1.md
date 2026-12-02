# Rapport de tests — Lot 1 : socle et contrôles unitaires

- Dernière exécution : 02/12/2026
- Environnement de construction : Ubuntu 24.04, GnuCOBOL 3.1.2 (`-std=ibm-strict -Wall`), Python 3.13
- Statut du lot : **terminé**. Règles livrées : RG-06, RG-07, RG-10, RG-12. RG-08 reste « en cours » : le volet format est livré, la vérification que le compte est tenu par la banque relève du lot 3.

## Modules livrés

| Module | Règle | Rôle | Codes de rejet |
| --- | --- | --- | --- |
| VIRIBAN | RG-07, RG-08 | IBAN : pays du registre, longueur, structure BBAN, clé ISO 7064 MOD 97-10 | AC01 |
| VIRMNT | RG-06 | Montant de 0,01 à 999 999 999,99 euros, deux décimales au plus ; zone corrompue rejetée sans abend S0C7 | AM01, AM02, FF01 |
| VIRBIC | RG-10 | BIC facultatif ; s'il est fourni, 8 ou 11 caractères au format ISO 9362 | RC01 |
| VIRCAR | RG-12 | Jeu de caractères latin de l'EPC ; règles du « / » pour les identifiants | FF01 |

Les quatre modules reçoivent leurs données par LINKAGE, n'accèdent à aucun fichier, et compilent sans avertissement en dialecte IBM strict.

## Cycle TDD suivi

| Incrément | Rouge (squelette, tests écrits d'abord) | Vert |
| --- | --- | --- |
| VIRIBAN (01/12/2026) | 0 réussi sur 17 | 17 sur 17 |
| VIRMNT (02/12/2026) | 0 réussi sur 10 | 10 sur 10 |
| VIRBIC (02/12/2026) | 0 réussi sur 13 | 13 sur 13 |
| VIRCAR (02/12/2026) | 0 réussi sur 15 | 15 sur 15, après correction d'un libellé de 41 caractères signalé par le compilateur (`-Wtruncate`) |

## Résultats

| Famille | Outil | Résultat |
| --- | --- | --- |
| Tests unitaires COBOL | VIRIBUT, VIRMNUT, VIRBCUT, VIRCRUT | 55 cas réussis sur 55 |
| Tests de propriétés | pytest 9.1 + Hypothesis | 9 tests réussis, stables sur plusieurs graines aléatoires |
| Scénarios Gherkin | behave 1.3, en français | 4 fonctionnalités, 37 scénarios, 81 étapes réussis |
| Traçabilité | `tools/tracabilite.py` | 21 règles au référentiel, 4 livrées, aucune règle livrée sans test |

## Exécution sur le poste de Breda

Le 02/12/2026, la chaîne de tests a tourné deux fois sur le poste Windows de Breda, par Docker : après le premier incrément (VIRIBAN), puis sur le lot complet. Le lot complet donne le même résultat que l'environnement de construction : 4 fonctionnalités, 37 scénarios et 81 étapes Gherkin réussis, matrice de traçabilité sans erreur (21 règles, 4 livrées). Les étapes précédentes de `make ci` (tests unitaires COBOL, tests de propriétés) ont réussi, sans quoi `make` se serait arrêté. Le Dockerfile est vérifié.

## Ce que les tests de propriétés ont appris

Hypothesis a produit un contre-exemple à une propriété mal posée : « toute substitution d'un caractère dans un IBAN valide est détectée ». En remplaçant « 0 » par « Z » dans `IT83A0000000000000000000000`, on obtient `IT83A0000000000Z00000000000`, dont la clé est juste aussi. VIRIBAN et la bibliothèque de référence l'acceptent tous deux.

Explication : ISO 7064 MOD 97-10 détecte toute substitution d'un chiffre par un chiffre ou d'une lettre par une lettre. Une lettre valant deux chiffres dans le calcul, la garantie ne s'étend pas au remplacement d'un chiffre par une lettre. La propriété a été corrigée et le contre-exemple est gardé comme test de non-régression. Conséquence métier : un IBAN valide n'est pas forcément l'IBAN voulu par le client. C'est le rôle de la vérification du bénéficiaire (règlement (UE) 2024/886), hors périmètre de ce lot.

## Décisions prises pendant le lot

- Minuscules admises dans les segments de type `c` du BBAN, comme le permet le motif du schéma ISO 20022 ; la clé est calculée après passage en majuscules. Code pays en majuscules obligatoire.
- Montant à plus de deux décimales : rejet FF01. Le guide EPC interdit plus de deux décimales sans fixer de code ; choix projet, reporté dans le dossier (RG-06).
- Un montant non numérique est rejeté avant tout calcul (FF01) : sur z/OS, le calcul provoquerait un abend S0C7.
- BIC : contrôle de format seulement ; l'existence du BIC dans un annuaire n'est pas vérifiée.
- Règles du « / » appliquées aux seuls identifiants (MsgId, PmtInfId, EndToEndId), comme le prévoit le guide EPC ; un motif libre peut finir par « / ».

## Intégration continue

Le 02/12/2026, premier passage du workflow GitHub Actions (CI n° 1) sur le dépôt `Jn-mond/bancaire-vir`, déclenché par l'envoi du lot 2 : réussi en 42 secondes. Le workflow s'arrêtant à la première étape en échec, toutes les étapes ont réussi sur une machine vierge : installation de GnuCOBOL et de Python, vérification des fichiers générés, compilation en dialecte IBM strict, tests COBOL, tests Python, scénarios Gherkin, matrice de traçabilité.

## Points non vérifiés

- cobol-check : non exécuté dans l'environnement de construction ; les tests unitaires tournent avec des programmes de test COBOL natifs.
- Compilation sous Visual COBOL : à faire sur le poste de Breda.
- Table IBAN : à confronter une fois à la release du registre SWIFT en vigueur (point R5).
