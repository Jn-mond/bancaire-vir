# ADR 0005 — Orchestration de la chaîne et générations de fichiers

- Date : 02/12/2026
- Statut : accepté

## Contexte

Sur z/OS, la chaîne de nuit serait un job JCL (VIRJ0100) lancé par l'ordonnanceur : des steps enchaînés sous condition de code retour, des fichiers permanents en GDG et des fichiers temporaires `&&`. Le projet tourne sous Linux, WSL, Docker et GitHub Actions, sans z/OS. Le dossier de spécifications (section 9) prévoyait un script PowerShell pour enchaîner les programmes.

Il faut un orchestrateur qui :

- lance les programmes COBOL compilés en passant les fichiers par leurs noms de DD ;
- respecte les codes retour (0, 4, 12, 16) comme le ferait `COND=(4,LT)` ;
- garantit la reprise sans double imputation (RG-21) ;
- tourne à l'identique sur le poste de développement, dans Docker et dans l'intégration continue.

## Décision

1. **Orchestration en Python** (`virsepa.chaine`) plutôt qu'en PowerShell. PowerShell n'est pas installé dans l'image Docker ni sur le runner Ubuntu ; Python l'est déjà pour l'adaptateur d'entrée et les tests. Chaque programme est lancé avec ses fichiers passés en variables d'environnement `DD_<nom>`, mécanisme de GnuCOBOL qui reproduit l'affectation par DD du JCL : le code COBOL garde des clauses comme `SELECT F-PRM ASSIGN TO VIRPRM`, sans chemin.
2. **JCL de référence** : `jcl/VIRJ0100.jcl` décrit le même job pour z/OS (mêmes steps, mêmes DD, mêmes codes retour). Il n'est pas exécuté ; il sert de contrat entre la chaîne émulée et ce qu'un exploitant mainframe attendrait.
3. **Générations à la façon des GDG** : l'état permanent est rangé dans des dossiers `G0001`, `G0002`… et un fichier `COURANT` désigne la génération (0). Les steps 010 à 050 n'écrivent que dans le dossier de travail du jour (équivalent des fichiers `&&`). Le step 060 construit la génération suivante dans un dossier provisoire, la renomme (opération atomique), puis bascule `COURANT`.
4. **Origine des virements** : la zone `TRN-ORIGINE` (position 596) vaut `R` pour un virement de la remise du jour et `E` pour un virement qui sort de l'entrepôt. Le step 020 la positionne sur l'entrepôt, comme un `OUTREC OVERLAY=(596:C'E')` de DFSORT. Les contrôles RG-02 et RG-14 ne portent que sur les virements d'origine `R` : un virement entreposé a déjà été contrôlé à sa réception.
5. **VIRTRN passe de 600 à 610 octets** : ajout de `TRN-ORIGINE` et de `TRN-DATE-EXEC` (date d'exécution retenue par VIRCTL). Les six octets de réserve restent libres.

## Conséquences

- Un arrêt avant le step 060, quelle qu'en soit la cause, laisse la génération (0) intacte : on relance la chaîne entière et rien n'est imputé deux fois. C'est vérifié par un test pytest et un scénario Gherkin (RG-21).
- Un bouclage faux (RC 16) empêche la création de la génération : les soldes ne bougent pas.
- L'historique VIRHIS grandit d'une génération à l'autre ; VIRCTL n'en charge que la période de recherche des doublons. Sa purge relève du lot 5 (faite : ADR 0011).
- Les zones signées (soldes) sont en `SIGN LEADING SEPARATE` : lisibles et portables. Sur z/OS, une banque les stockerait plutôt en `COMP-3` ; le passage ne touche que les copybooks générés.
- Option écartée : simuler les GDG par des suffixes de fichier dans un même dossier. Le dossier par génération rend la bascule atomique et la relecture d'une journée simple.
