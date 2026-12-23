# Journal des modifications

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Numérotation : [SemVer](https://semver.org/lang/fr/), une version mineure par lot (voir [docs/CONTRIBUER.md](docs/CONTRIBUER.md)).

## [Non publié]

### Ajouté

- Normes de codage COBOL et JCL (`docs/NORMES_CODAGE.md`) : noms, maintenabilité, robustesse, portabilité z/OS, modernisation, et écarts relevés dans le code existant.

## [0.4.0] - 2026-12-21

Lot 4 : sorties ISO 20022 et processus de livraison. Première version livrée par le circuit construction, recette, production.

### Ajouté

- Lot 4, sorties ISO 20022 (STEP070, VIRADPAC) : pacs.008.001.08 des virements émis, réglés à la date d'exécution (RG-18) ; un pain.002.001.10 par remise rejetée, aucun pour une remise acceptée (RG-19). Messages validés contre les schémas EPC, étape relançable seule à l'identique.
- RG-22, BIC de la banque du bénéficiaire déduit de l'IBAN par un annuaire synthétique (`data/ref/VIRBQE.csv`) : un IBAN seul vers une banque inconnue est rejeté RC01 avant tout débit (ADR 0007). 22 règles livrées sur 22.
- Processus de développement et de livraison : `docs/CONTRIBUER.md`, modèle de pull request, `CODEOWNERS`, mises à jour Dependabot.
- Workflow `release.yml`, construire une fois et promouvoir : l'image Docker est construite à partir de l'étiquette `vX.Y.Z` posée sur `main`, publiée sur GHCR avec une attestation de provenance, recettée par son empreinte (non-régression et chaîne de nuit), puis promue en production sans reconstruction après approbation manuelle. La release GitHub porte les preuves.
- Contrôle du titre de PR au format Conventional Commits (job `titre-pr`), le titre devenant le message du commit fusionné.
- Contrôle du code Python par ruff (`make lint`), inclus dans `make ci`.

### Modifié

- CI : actions figées par empreinte de commit, nouveau job qui construit l'image Docker et y lance `make ci`, preuves publiées comme artefacts, exécutions périmées annulées, permissions en lecture seule, délai maximal par job. La CI tourne sur les pull requests vers `main`, sur `main` et à la demande, et non plus sur chaque push de branche.

### Corrigé

- Tests de propriétés : `zip(..., strict=True)` partout où l'on confronte les entrées aux résultats d'un pilote COBOL. Un pilote qui rendrait moins de résultats que demandé faisait passer le test sans rien vérifier.

## [0.3.0] - 2026-12-02

Lot 3 : moteur COBOL VIRCTL, VIRIMP, VIRBCL et chaîne de nuit VIRJ0100 ; 19 règles livrées sur 21, reprise sans double débit, bouclage. Version antérieure au processus de livraison : pas de release GitHub.

## [0.2.0] - 2026-12-02

Lot 2 : adaptateur d'entrée pain.001.001.09 (schéma EPC, nombre et total déclarés, conversion en VIRTRN). Version antérieure au processus de livraison : pas de release GitHub.

## [0.1.0] - 2026-12-02

Lots 0 et 1 : socle, contrôles unitaires COBOL de l'IBAN, du BIC, du montant et du jeu de caractères. Version antérieure au processus de livraison : pas de release GitHub.

[Non publié]: https://github.com/Jn-mond/bancaire-vir/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Jn-mond/bancaire-vir/releases/tag/v0.1.0
