# Rapport de tests — Lot 3 : moteur COBOL et chaîne de nuit

- Date d'exécution : 02/12/2026
- Environnement de construction : Ubuntu 24.04, GnuCOBOL 3.1.2, Python 3.13
- Statut du lot : **terminé**. Règles livrées : RG-02, RG-05, RG-08 (volet compte tenu), RG-09, RG-14, RG-15, RG-16, RG-17, RG-20, RG-21.

## Composants livrés

| Composant | Rôle |
| --- | --- |
| `src/batch/VIRCTL.cbl` (STEP030) | Contrôle de chaque virement : devise, montant, IBAN, BIC, noms, jeu de caractères, identifiant, doublons, date d'exécution, adresses. Remise en double rejetée en entier. Oriente vers l'imputation du jour ou l'entrepôt |
| `src/batch/VIRIMP.cbl` (STEP040) | Imputation : compte tenu, statut du compte, provision (solde + découvert autorisé). Écrit l'historique avec soldes avant et après, les virements émis et la nouvelle génération des comptes |
| `src/batch/VIRBCL.cbl` (STEP050) | Bouclage : entrée = émis + entreposés + rejetés, en nombre et en montant ; RC 16 sinon |
| `virsepa.chaine` | Orchestration des steps 010 à 060, passage des fichiers par DD, générations G0001, G0002… (ADR 0005) ; démonstration `make chaine-demo` |
| `virsepa.calendrier` | Calendrier T2 : fermé le samedi, le dimanche, le 1er janvier, le Vendredi saint, le lundi de Pâques, le 1er mai, le 25 et le 26 décembre |
| `jcl/VIRJ0100.jcl` | JCL de référence du même job pour z/OS (non exécuté) |
| Copybooks VIRCPT, VIRHIS, VIRMSG, VIRCAL, VIRPRM | Générés depuis `virsepa.enregistrements`, vérifiés par l'intégration continue |
| `specs/rg_chaine_nuit.feature` | Scénarios Gherkin du traitement de nuit |

## Cycle TDD suivi

| Étape | Résultat |
| --- | --- |
| Rouge | `tests/python/test_chaine.py` (20 tests) écrit avant le code : le fichier ne se charge pas, le module `virsepa.chaine` n'existant pas |
| Compilation | Premier passage refusé : deux avertissements `-Warithmetic-osvs` dans VIRBCL (somme de trois compteurs par `COMPUTE` puis `ADD ... GIVING`). Réécrit en `MOVE` puis `ADD ... TO` ; zéro avertissement COBOL sur les trois programmes |
| Vert, premier passage | 9 tests réussis, 1 en échec : un virement entreposé le mercredi pour le samedi était rejeté le vendredi comme remise en double (AM05, RG-02). Cause : il revenait de l'entrepôt avec l'origine `R`. Correction : le step 020 lui donne l'origine `E` (ADR 0005, décision 4) |
| Vert | 20 tests de la chaîne réussis, puis toute la non-régression |
| Ajouts | Tests du calendrier T2 (8, dont une propriété Hypothesis sur Pâques) ; fonctionnalité Gherkin du traitement de nuit (9 scénarios) |

## Résultats

| Famille | Résultat |
| --- | --- |
| Tests unitaires COBOL (lots 1 à 3, non-régression) | 55 cas réussis sur 55 |
| Tests Python (chaîne, calendrier, adaptateur, propriétés, dispositions, générateur) | 75 réussis |
| Scénarios Gherkin | 6 fonctionnalités, 52 scénarios, 181 étapes réussis |
| Traçabilité | 21 règles au référentiel, 19 livrées, aucune sans test |
| Démonstration `make chaine-demo` | Remise de 3 lots et 60 virements traitée du 02/12 au 07/12/2026 : 60 entreposés le 02/12 ; 40 émis le 03/12 ; 19 émis le 07/12 (lot demandé pour le samedi 05/12) et 1 rejeté AM04 ; bouclage juste chaque jour ; générations G0002 à G0005 |

## Vérifications marquantes

- **Soldes au centime** : remise de 1 250,00 et 89,90 sur un compte à 10 000,00 → solde 8 660,10, historique avec solde avant 10 000,00 et après 8 750,00 pour le premier virement. Dans la démonstration, 1 450 000,00 − 538 925,09 − 340 283,51 = 570 791,40, valeur relue dans la génération G0003.
- **Calendrier T2** : un virement demandé pour Noël 2026 est exécuté le lundi 28 décembre ; un virement demandé pour le samedi 5 décembre est entreposé, puis émis le lundi 7 avec le compte débité ce jour-là seulement.
- **Reprise** : chaîne arrêtée avant le step 050, puis relancée en entier : un seul débit, génération G0002 créée une seule fois.
- **Bouclage faux** : VIRBCL lancé sur un fichier d'émis doublé rend le code retour 16.
- **Remise en double** : un seul rejet de niveau F qui porte 2 virements et 1 339,90 euros ; aucun débit.

## Décisions prises pendant le lot

- Orchestration en Python, JCL de référence, générations : ADR 0005.
- Choix d'interprétation de RG-02, RG-14, RG-16 et RG-17, et ordre des contrôles : ADR 0006.
- VIRTRN passe de 600 à 610 octets (origine et date d'exécution retenue).

## Points non vérifiés

- Le JCL VIRJ0100 n'a été exécuté sur aucun z/OS. Sa syntaxe suit les conventions IBM (colonnes 1 à 71, `COND=(4,LT)`, GDG en `(+1)` créées au dernier step) mais n'a pas passé de contrôle de syntaxe JCL.
- Lot 3 vérifié dans l'environnement de construction ci-dessus. À confirmer sous Docker sur le poste de Breda et par l'intégration continue GitHub Actions après l'envoi.
- Les trois schémas EPC sont toujours versionnés : confirmer que leur diffusion est permise avant de rendre le dépôt public.
