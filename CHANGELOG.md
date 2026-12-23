# Journal des modifications

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Numérotation : [SemVer](https://semver.org/lang/fr/), une version mineure par lot jusqu'au lot 5, puis selon l'effet du changement (voir [docs/CONTRIBUER.md](docs/CONTRIBUER.md)).

## [Non publié]

### Ajouté

- Aucun test anonyme : un test Python, un scénario ou un cas COBOL qui ne cite aucune règle fait échouer l'intégration continue. Un test Python sans règle donne sa raison avec `technique("raison")`. 45 tests étiquetés, dont 8 rattachés à la règle qu'ils vérifiaient déjà.

## [0.6.0] - 2026-12-23

Codes de rejet plus précis dans les comptes rendus aux clients (pain.002). **Avant d'installer**, prévenir les clients dont le logiciel lit AM10, AM18 ou RC01. Terminer la chaîne en cours, STEP070 compris, avec la version installée. Aucune reprise de données : un rejet déjà rendu garde son code.

### Modifié

- Codes de rejet plus précis dans les pain.002 (ADR 0014). RG-03 : AM19 (nombre) et AM16 (somme) pour la remise, AM20 et AM17 pour le lot, à la place d'AM18 et AM10. RG-22 : RC04, banque du bénéficiaire inconnue, à la place de RC01. Adapter un logiciel qui lit les anciens codes. Les virements rejetés restent les mêmes.

### Documentation

- Analyse d'impact de la vérification du bénéficiaire, à partir du règlement (UE) 2024/886, des réponses de la Commission européenne et des documents de l'EPC et du CFONB : `docs/analyses/VERIFICATION_BENEFICIAIRE.md`.
- `CONTRIBUER.md` : la règle GitHub des étiquettes `v*` interdit aussi leur création.
- Sources officielles relues : liste ISO des codes de rejet, annexe IV du rulebook SCT v1.2, registre IBAN de SWIFT. Aucun écart sur les règles ni sur la table IBAN ; des codes de rejet plus précis ont été adoptés (ADR 0014).

## [0.5.2] - 2026-12-23

Nouveaux noms des composants, et corrections trouvées avec Visual COBOL. Terminer la chaîne en cours, STEP070 compris, avec la version installée, puis installer le JCL et les programmes ensemble : les programmes ont changé de nom. Aucune reprise de données.

### Modifié

- Noms des composants (ADR 0013) : `PG` programme principal, `SP` sous-programme, `CP` copie, `UT` test unitaire, puis application et objet. Les fichiers, les DD, les jobs et les résultats ne changent pas.
- Les messages de la chaîne commencent par les nouveaux noms : `VIRBCL;BOUCLAGE;OK` devient `PGVIRBCL;BOUCLAGE;OK`. Adapter une surveillance qui les lit.

### Corrigé

- Une date impossible dans un fichier de la chaîne rend 12 avec tout compilateur. Avec Visual COBOL, elle arrêtait brutalement PGVIRCTL ou PGVIRPUR. Le nouveau sous-programme `SPVIRDAT` contrôle les dates.
- RG-16 : une date demandée impossible et antérieure au jour de traitement était prise pour une date passée. Elle arrête la chaîne (code 12). Le schéma l'exclut à la réception : seul un fichier abîmé ensuite pouvait la porter.
- Le pilote de test `PGVIRPIL` lit un fichier au lieu de l'entrée standard, dont la lecture diffère sur z/OS.
- L'intégration continue compare toutes les copies générées à leur définition. `VIRRCU` était oublié.
- Un commentaire COBOL dépassait la colonne 72. Un test contrôle désormais la longueur des lignes COBOL et JCL.

### Documentation

- Première vérification avec Visual COBOL, en ASCII et en EBCDIC : méthode, résultats et écarts dans l'ADR 0002.
- Dossier de spécifications 2.0 dans le dépôt (`docs/SPECIFICATION.md`), à jour de cette version. Un test compare ses tableaux au code : règles, codes de rejet, formats, étapes, capacités.

## [0.5.1] - 2026-12-23

Écarts trouvés en comparant la version 0.5.0 au dossier de spécifications (ADR 0012). Terminer la chaîne en cours, STEP070 compris, avec la version installée avant de passer à celle-ci. Aucune reprise de données.

### Corrigé

- RG-20 : le bouclage commence dès la réception. Un virement perdu, doublé ou d'un montant changé entre le fichier du client et la chaîne, ou à la relecture de l'entrepôt, arrête la chaîne (code 16) au lieu de passer inaperçu.
- RG-15 : un virement entreposé est débité avant ceux de la remise du jour, qui pouvaient prendre sa provision.
- RG-19 : `MsgId`, `PmtInfId` et `EndToEndId` sont rendus avec leurs espaces de début et de fin.
- RG-19 : quand deux lots d'une remise portaient le même nom, le rejet de l'un en entier cachait les rejets de l'autre dans le pain.002.
- RG-12 : une espace insécable au bord d'une référence est rejetée (FF01) au lieu d'être effacée.

### Modifié

- `VIRRCU` passe de 80 à 100 octets et porte le nombre et le total reçus. `VIRREJ` passe de 190 à 200 octets. `VIRTRN` garde sa longueur.
- VIRBCL lit trois fichiers de plus : `VIRRCU`, `VIRREJA` et `VIRATTV` (entrepôt de la veille).

## [0.5.0] - 2026-12-23

Lot 5 : adresse complète, remises retenues dès leur réception, purge de l'historique avec archivage. Terminer la chaîne en cours avec la version installée avant de passer à celle-ci.

**Reprise à faire à l'installation** : convertir les virements entreposés avec `python -m virsepa.reprise <dossier de l'état>` (ADR 0009). Sans elle, la chaîne s'arrête avec le code 12, sans rien changer.

**À conserver** : les fichiers `VIRHISA` des anciennes générations, archive légale des virements (ADR 0011).

### Ajouté

- Adresse complète du donneur d'ordre et du bénéficiaire, du pain.001 au pacs.008 : tous les champs admis par l'EPC. Seuls la ville et le pays étaient gardés.
- `virsepa.reprise` et son JCL de référence `VIRJ0090` : conversion de l'entrepôt des versions 0.4.x.
- Marque de format dans chaque enregistrement VIRTRN : un fichier d'une autre version est refusé.
- Purge de l'historique (`VIRPUR`, STEP045) : les virements de plus de 30 jours passent de `VIRHIS` à l'archive `VIRHISA` de la génération du jour. VIRBCL vérifie qu'aucun n'est perdu ni changé (ADR 0011).

### Modifié

- RG-02 : une remise rejetée en entier par RG-03 ou RG-22 est retenue. Le client doit la renvoyer sous un nouveau `MsgId`, sinon elle est rejetée AM05 (ADR 0010). Un fichier hors schéma (RG-01) n'est pas retenu.
- `python -m virsepa.remise` écrit un fichier de plus, `VIRRCU`.
- Une date de traitement antérieure au dernier passage est refusée (code 12) : après une purge, un doublon pourrait passer.
- VIRTRN passe de 610 à 2 000 octets.
- RG-12 contrôle toutes les zones d'adresse, et plus seulement la ville : une rue avec un caractère hors du jeu EPC (`é`, `&`) fait rejeter le virement (FF01).
- Sous-programmes `VIRBIC`, `VIRCAR`, `VIRIBAN` et `VIRMNT` : codes retour nommés (niveaux 88 des copybooks d'interface) et préfixe `L-` pour la `LOCAL-STORAGE`. Aucun changement de résultat.
- `BLOCK CONTAINS 0 RECORDS` dans toutes les `FD` : sur z/OS, le système choisit la taille de bloc.

### Corrigé

- RG-02 : quand le premier lot d'une remise était rejeté à l'entrée, l'émetteur retenu était celui du lot suivant. La remise corrigée et renvoyée sous le même `MsgId` n'était pas reconnue, et ce lot pouvait être payé deux fois.
- Une date de traitement hors du calendrier chargé est refusée (code 12), même un jour sans virement. Une année mal saisie vidait la liste des remises reçues.

## [0.4.2] - 2026-12-23

Première version livrée avec les corrections de la 0.4.1 : l'étiquette `v0.4.1` existe, mais son image n'a jamais été publiée. Le code de la chaîne est celui de la 0.4.1. Terminer la chaîne en cours avec la 0.4.0 avant d'installer cette version.

### Corrigé

- Livraison : l'envoi de l'image vers GHCR échouait (`unknown blob`). Il passe par skopeo, avec cinq essais.

## [0.4.1] - 2026-12-23

Version corrective : aucun incident silencieux dans la chaîne de nuit (ADR 0008). Terminer la chaîne en cours avec la 0.4.0 avant d'installer cette version.

### Ajouté

- Normes de codage COBOL et JCL (`docs/NORMES_CODAGE.md`) : noms, maintenabilité, robustesse, portabilité z/OS, modernisation, et écarts relevés dans le code existant.
- Tests `test_zero_erreur.py` (un test par défaut corrigé ci-dessous) et `test_conservation.py` (semaines de traitement tirées au hasard : pas un centime perdu ni payé deux fois).

### Modifié

- RG-20 : le bouclage contrôle aussi les comptes et l'historique, au centime. VIRBCL lit trois fichiers de plus (`VIRCPT`, `VIRCPTN`, `VIRHISJ`).
- Les identifiants et les noms des messages émis portent le numéro de génération (`pacs008-20261203-G0003.xml`).
- Compilation COBOL avec les contrôles à l'exécution (`-debug`).

### Corrigé

Défauts de la version 0.4.0 (ADR 0008) :

- Un commentaire XML dans un montant faussait le débit (100,00 lu 1).
- Un doublon d'un virement encore entreposé était payé deux fois (RG-14).
- Un programme COBOL planté passait pour un succès et la génération était validée.
- Disque plein, fichier coupé ou donnée illisible : le programme rendait 0. Il rend 12.
- Un virement entreposé réglé en retard était débité mais jamais émis. Il part, avec une alerte.
- Un identifiant client illisible ou vide empêchait l'émission de tous les virements du jour.
- Une date d'exécution avec fuseau horaire, ou une année à cinq chiffres, faisait planter la chaîne.
- Deux passages le même jour donnaient des messages de même identifiant.
- pain.002 d'une remise en double : nombre et total du fichier d'origine rétablis, et rejet d'un virement entreposé de la même remise rendu à part.
- Deux clients employant le même identifiant de remise pouvaient recevoir un compte rendu commun. VIRREJ passe à 190 octets pour les séparer : terminer la chaîne en cours avant d'installer cette version.
- STEP070 : fichier absent signalé, messages écrits tous ou aucun, messages périmés retirés.
- Une coupure juste avant la bascule de génération bloquait toutes les relances ; deux chaînes simultanées pouvaient partir des mêmes soldes.
- Une coupure de courant pouvait laisser des fichiers vides dans la génération active ; un fichier des comptes vide était accepté.
- Un schéma XSD abîmé faisait planter la chaîne au lieu de rendre 12 ; le `MsgId` d'une remise non conforme pouvait être perdu ou lu dans un commentaire.
- L'annuaire refusait des IBAN en minuscules que VIRIBAN accepte (RG-22) ; un texte trop long était tronqué sans erreur.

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

[Non publié]: https://github.com/Jn-mond/bancaire-vir/compare/v0.6.0...HEAD
[0.6.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.5.2...v0.6.0
[0.5.2]: https://github.com/Jn-mond/bancaire-vir/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/Jn-mond/bancaire-vir/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.4.2...v0.5.0
[0.4.2]: https://github.com/Jn-mond/bancaire-vir/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/Jn-mond/bancaire-vir/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/Jn-mond/bancaire-vir/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Jn-mond/bancaire-vir/releases/tag/v0.1.0
