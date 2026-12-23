# Rapport de tests — Lot 4 : sorties pain.002 et pacs.008

- Date d'exécution : 21/12/2026
- Environnement de construction : conteneur Docker `bancaire-vir` (Debian bookworm, GnuCOBOL 3.1.2, Python 3.13) sur le poste de Breda, sources montées dans le conteneur
- Statut du lot : **terminé**. Règles livrées : RG-18, RG-19, et RG-22, nouvelle règle (ADR 0007). Le référentiel compte 22 règles, toutes livrées.
- Livraison : version [0.4.0](https://github.com/Jn-mond/bancaire-vir/releases/tag/v0.4.0), recettée le 21/12/2026 et promue en production le 23/12/2026 après approbation, image `sha256:6ec761453f1ba2fba8d7ca27f44dc2e54c860364b61e4e4502f19f5686811505`.

## Composants livrés

| Composant | Rôle |
| --- | --- |
| `src/python/virsepa/sorties.py` (STEP070, VIRADPAC) | pacs.008.001.08 des virements émis du jour ; pain.002.001.10 par remise rejetée ; contrôle de la date de règlement ; validation de chaque message contre le schéma EPC |
| `src/python/virsepa/annuaire.py` et `data/ref/VIRBQE.csv` | Annuaire synthétique des banques : identifiant national lu aux positions du registre IBAN SWIFT, puis BIC |
| `src/python/virsepa/remise.py` (STEP010) | RG-22 : virement « IBAN seul » vers une banque absente de l'annuaire rejeté RC01, avant tout débit |
| `src/python/virsepa/chaine.py` | STEP060 range aussi VIREMI et VIRREJ du jour dans la génération ; STEP070 les lit ; la démonstration affiche les messages produits |
| `src/python/virsepa/generateur.py` | Bénéficiaires tirés dans l'annuaire ; compte du donneur d'ordre tenu par la banque de démonstration (code banque 30004) |
| `jcl/VIRJ0100.jcl` | STEP070 et DD VIRBQE ; reprise par `RESTART=STEP070` |
| `specs/rg18_rg19_sorties.feature` | Scénarios Gherkin des sorties et de RG-22 |
| `docs/adr/0007-sorties-iso20022-et-bic-deduit.md` | Précision de RG-18 et RG-19, création de RG-22, limites connues |

## Cycle TDD suivi

| Étape | Résultat |
| --- | --- |
| Analyse | Les schémas EPC imposent le BIC de la banque du bénéficiaire dans le pacs.008, mais pas dans le pain.001 (règle « IBAN seul »). Le pain.002 n'admet que le statut RJCT. D'où la création de RG-22 (ADR 0007) |
| Rouge | `tests/python/test_sorties.py` (19 tests), `tests/python/test_annuaire.py` (14 tests) et 3 tests RG-22 dans `test_remise.py` écrits avant le code. Le chargement échoue : le module `virsepa.sorties` n'existe pas |
| Vert | 111 tests Python réussis dès le premier passage après écriture de `sorties.py`, `annuaire.py`, du contrôle RG-22 et du branchement STEP070 |
| Ajout | Fonctionnalité Gherkin des sorties (5 scénarios) |
| Remaniement | La remise de démonstration (graine 1) ne montrait plus de rejet, puisque les tirages du générateur avaient changé. Graine 39 retenue, qui couvre les trois jours d'émission et un rejet AM04 |
| Remaniement (contrôle ruff du processus de livraison) | Le jeu d'essai de la chaîne (état initial, remises, lancement) quitte `test_chaine.py` pour `tests/python/jeu_essai.py`, et la fixture `etat` passe dans `conftest.py` : `test_sorties.py` n'importe plus une fixture d'un autre module de tests |

## Résultats

| Famille | Résultat |
| --- | --- |
| Tests unitaires COBOL (non-régression des lots 1 à 3, aucun programme COBOL modifié) | 55 cas réussis sur 55 |
| Tests Python (sorties, annuaire, chaîne, calendrier, adaptateur, propriétés, dispositions, générateur) | 111 réussis |
| Scénarios Gherkin | 7 fonctionnalités, 57 scénarios, 217 étapes réussis |
| Traçabilité | 22 règles au référentiel, 22 livrées, aucune sans test |
| `make ci` depuis un dossier `build` vide | Code retour 0 |
| Démonstration `make chaine-demo` | 20 virements émis le 03/12, 20 le 04/12, 19 le 07/12 et 1 rejeté AM04 ; un pacs.008 par jour d'émission, un pain.002 le 07/12 ; bouclage juste chaque jour, générations G0002 à G0005 |

## Vérifications marquantes

- **Conformité EPC** : chaque message produit par les tests et par la démonstration est validé contre `EPC115-06_2025_V1.0_pacs.008.001.08.xsd` ou `EPC132-08_2025_V1.0_pain.002.001.10.xsd`.
- **Seuls les rejets** : une remise entièrement acceptée ne reçoit aucun pain.002. Une remise en double reçoit un statut de groupe RJCT AM05, avec 2 virements et 1 339,90 euros écartés. Un lot au nombre déclaré faux reçoit un `PmtInfSts` RJCT AM18.
- **Rejet différé** : un virement entreposé le mercredi pour le samedi, rejeté le lundi pour provision insuffisante, reçoit son compte rendu le lundi. Il est rendu dans un pain.002 distinct de celui de la remise reçue ce même lundi.
- **Date de règlement** : un virement demandé pour le samedi 5 décembre est réglé le lundi 7 (`IntrBkSttlmDt` 2026-12-07), une date demandée passée est réglée le jour de traitement. Deux propriétés Hypothesis (200 exemples chacune, 2026 à 2028) vérifient la règle de date. Un virement entreposé est réglé le premier jour ouvrable T2 à partir de son échéance, et refusé s'il l'est un jour plus tard. Un virement de la remise du jour est réglé le jour même.
- **BIC** : déduit de l'annuaire (DE89… vers DEMCDEF0) ou repris du client quand il le donne. Un IBAN seul vers une banque inconnue est rejeté RC01 sans débit et rapporté au client.
- **Reprise** : `sorties.emettre` relancé seul sur la génération du jour redonne exactement les mêmes octets pour le pacs.008 et le pain.002.

## Points non vérifiés

- Le STEP070 du JCL VIRJ0100 n'a été exécuté sur aucun z/OS (même réserve que pour le lot 3).
- Lot 4 vérifié dans le conteneur Docker ci-dessus, après remise à jour sur `main` (processus de livraison, #1). Le passage par l'intégration continue GitHub Actions et la livraison en version 0.4.0, notés ici comme restant à faire, ont été réalisés depuis (voir en tête).
- Le dossier de spécifications du lot 0 n'était pas disponible : RG-18 et RG-19 ont été précisées dans l'ADR 0007 d'après leur libellé et les textes de l'EPC. Il faut reporter ces précisions, et la nouvelle règle RG-22, dans le dossier (version 1.1).
- Hors périmètre, noté pour le lot 5 : adresse complète dans le pacs.008 (VIRTRN ne garde que ville et pays), heure limite de réception, circuit interne pour les virements « on-us ».
