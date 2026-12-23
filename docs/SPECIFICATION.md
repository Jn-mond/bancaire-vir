# BANCAIRE-VIR — Dossier de spécifications

| Élément | Valeur |
| --- | --- |
| Version du dossier | 2.0 du 23/12/2026, à jour de la version 0.6.0 du code |
| Remplace | Version 1.0, validée le 02/12/2026 (lot 0). Les écarts sont en section 13 |
| Auteur | Jean Markenson Mondesir — TRINOVA Consulting |
| Nature | Projet personnel de démonstration, données entièrement synthétiques. Ce n'est pas une solution prête pour la production |

Ce dossier dit **ce que la chaîne doit faire**. Les ADR (`docs/adr/`) disent pourquoi. Une règle nouvelle ou modifiée est écrite ici, dans la même PR que ses tests et son code. `tests/python/test_specification.py` compare les tableaux de ce dossier au code : règles, codes de rejet, formats, étapes et capacités.

## 1. Objet

BANCAIRE-VIR traite une remise de virements SEPA (SCT) déposée par un client entreprise : réception du fichier ISO 20022, contrôles réglementaires, imputation sur les comptes, émission vers la compensation, compte rendu des rejets.

Principe directeur : **aucune erreur ne passe en silence**. En cas de doute sur une donnée ou un fichier, la chaîne s'arrête sans rien valider, plutôt que de rendre un résultat faux.

Vocabulaire :

- **Remise** : le fichier du client (pain.001). Elle contient un ou plusieurs **lots** (`PmtInf`), chacun avec un ou plusieurs **virements** (`CdtTrfTxInf`).
- **Entrepôt** : les virements acceptés dont la date d'exécution est future.
- **Génération** : l'état complet des fichiers permanents après une nuit de traitement.
- **SDD** désigne ici le développement piloté par la spécification (*Spec-Driven Development*), et non le prélèvement SEPA (*SEPA Direct Debit*), hors périmètre.

## 2. Référentiel officiel

Chaque règle renvoie à l'un de ces textes. Les versions de R1 à R10 ont été vérifiées le 01/12/2026 sur les sites des émetteurs. R11 à R13 ont été ajoutés pendant les lots 3 à 5, avec les décisions qui s'y réfèrent ; R14 à R17 l'ont été avec l'analyse d'impact du 23/12/2026.

| Code | Texte | Émetteur | Version et dates | Ce que le projet en tire |
| --- | --- | --- | --- | --- |
| R1 | SEPA Credit Transfer Scheme Rulebook 2025 (EPC125-05) | EPC | v1.2, en vigueur depuis le 30/09/2026 ; règles lues dans la v1.0, changements lus dans l'annexe IV de la v1.2 | Montant, euro, délai, IBAN, BIC, motifs de rejet, adresses |
| R2 | SCT Customer-to-PSP Implementation Guidelines 2025 (EPC132-08) | EPC | v1.0 du 28/11/2024, en vigueur le 05/10/2025 | Messages pain.001.001.09 et pain.002.001.10, jeu de caractères, longueurs, codes de statut |
| R3 | Guidance on Reason Codes for SCT R-transactions (EPC135-18) | EPC | v6.1 du 30/09/2026 | Codes ISO de rejet et leur usage |
| R4 | SCT Inter-PSP Implementation Guidelines 2025 (EPC115-06) | EPC | v1.0 du 28/11/2024, en vigueur le 05/10/2025 | Message pacs.008.001.08 |
| R5 | IBAN Registry, norme ISO 13616 | SWIFT | Données reprises par le paquet schwifty, version figée (ADR 0003) ; comparées au fichier de SWIFT le 23/12/2026 | Longueur et structure de l'IBAN par pays |
| R6 | Règlement (UE) n° 260/2012 | Parlement européen et Conseil | 14/03/2012, modifié par R7 | IBAN obligatoire, format XML ; IBAN seul suffisant (art. 5, § 7) |
| R7 | Règlement (UE) 2024/886 | Parlement européen et Conseil | 13/03/2024 | Vérification du bénéficiaire, obligatoire en zone euro depuis le 09/10/2025 : [analyse d'impact](analyses/VERIFICATION_BENEFICIAIRE.md), point ouvert (section 11) |
| R8 | Code monétaire et financier, art. L133-4, L133-9, L133-13 | République française | En vigueur depuis le 13/01/2018 | Jour ouvrable, moment de réception, délai d'exécution |
| R9 | Provision of Addresses under the EPC Payment Schemes (EPC153-22) | EPC | v2.0, puis v2.1 | Adresses structurées, hybrides, non structurées |
| R10 | Liste externe ISO 20022 ExternalStatusReason1Code | ISO 20022 Registration Authority | Édition 3Q2026, v1 | Codes de rejet : définitions, et codes hors liste EPC |
| R11 | Directive (UE) 2015/2366, art. 78 et 83 | Parlement européen et Conseil | 25/11/2015 | Moment de réception, délai D+1 (ADR 0007) |
| R12 | Code de commerce, art. L123-22 ; Code monétaire et financier, art. L561-12 | République française | — | Conservation dix ans et cinq ans (ADR 0011) |
| R13 | Calendrier de T2, communiqué du 14/12/2000 | BCE | En vigueur depuis 2002 | Jours ouvrables |
| R14 | Verification Of Payee Scheme Rulebook (EPC218-23) | EPC | v1.1 du 16/03/2026, en vigueur depuis le 20/09/2026 | Analyse d'impact de la vérification du bénéficiaire |
| R15 | Vérification du bénéficiaire : guide client-banque, guide « VoP Status Report », brochure | CFONB | v1.0 de 09/2025 pour les guides, v1.1 de 09/2026 pour la brochure | Même analyse : remises de fichiers et compte rendu |
| R16 | Recommendations for the Matching Processes under the VOP Scheme Rulebook (EPC288-23) | EPC | v2.0 de 11/2026 | Même analyse : comparaison des noms |
| R17 | Questions-réponses sur la mise en œuvre du règlement (UE) 2024/886 | Commission européenne | Lu le 23/12/2026 | Même analyse : renonciation, lots, virements à date future |

Deux points datés :

- **Rulebook v1.2** : d'après son annexe IV, les v1.1 et v1.2 ne changent que la date de fin des adresses non structurées.
- **Adresses non structurées** : la fin était fixée au 22/11/2026 (v1.0), puis au 15/11/2026 (v1.1). En septembre 2026, l'EPC l'a repoussée à une date non encore fixée. C'est un paramètre (RG-17).

Les messages sont validés contre les schémas XSD de l'EPC, plus stricts que ceux de la norme ISO (ADR 0004, `schemas/SOURCE.md`).

## 3. Périmètre

La chaîne joue le rôle de la banque du donneur d'ordre, entre la remise du client et l'envoi vers la chambre de compensation. Elle travaille par lots, sur une banque et des clients fictifs.

| Dans le périmètre | Hors périmètre |
| --- | --- |
| Réception d'une remise pain.001.001.09 par nuit de traitement | Virement instantané (SCT Inst) et prélèvement SEPA |
| Contrôles de forme (schéma) et de fond (règles EPC et règles de la banque) | Vérification du bénéficiaire (R7) : point ouvert |
| Contrôle du compte du donneur d'ordre : existence, statut, provision | Côté banque du bénéficiaire : réception, retours, rappels |
| Entreposage des virements à date future | Compensation réelle et règlement interbancaire |
| Imputation, historique, purge et archivage | Filtrage sanctions et lutte anti-blanchiment |
| Émission pacs.008.001.08 vers la compensation | Devises autres que l'euro |
| Compte rendu de rejets pain.002.001.10 | Écrans et application en ligne |
| Relance sans double débit après incident | Heure limite de réception (*cut-off*) : ce qui est reçu le jour J est traité la nuit de J |
| BIC déduit de l'IBAN | Circuit interne entre deux comptes de la banque : ces virements partent aussi en pacs.008 |

Données du pain.001 non transportées jusqu'au pacs.008 : `UltmtDbtr`, `UltmtCdtr`, `Purp`, catégorie de paiement, motif structuré (ADR 0007).

## 4. Architecture et chaîne de traitement

Le XML reste aux deux extrémités, dans des adaptateurs Python. Les règles métier vivent dans des programmes COBOL qui ne lisent que des enregistrements fixes (ADR 0001).

```mermaid
flowchart TD
    P["Remise pain.001"] --> S10["STEP010 PGVIRADE<br/>schéma, totaux, BIC"]
    S10 --> S20["STEP020 SORT<br/>entrepôt, puis remise du jour"]
    A[("Entrepôt de la veille")] --> S20
    S20 --> S30["STEP030 PGVIRCTL<br/>contrôles et dates"]
    S30 --> S40["STEP040 PGVIRIMP<br/>compte, provision, débit"]
    S40 --> S45["STEP045 PGVIRPUR<br/>purge et archive"]
    S45 --> S50["STEP050 PGVIRBCL<br/>bouclage"]
    S50 -->|"tout est juste"| S60["STEP060 ICETOOL<br/>nouvelle génération"]
    S50 -->|"écart : code 16"| X["Arrêt, rien n'est validé"]
    S60 --> S70["STEP070 PGVIRADS<br/>messages de sortie"]
    S70 --> C["pacs.008 vers la compensation"]
    S70 --> R["pain.002 vers le client"]
```

### Étapes du job VIRJ0100

| Étape | Programme | Rôle |
| --- | --- | --- |
| STEP010 | PGVIRADE | pain.001 → VIRTRN. Applique RG-01, RG-03 et RG-22 (et RG-04, RG-11, RG-13 par le schéma). Transmet le nombre et le total reçus |
| STEP020 | SORT | Virements entreposés, puis remise du jour. Les entreposés portent l'origine E |
| STEP030 | PGVIRCTL | RG-02, RG-05 à RG-08, RG-10 à RG-14, RG-16, RG-17. Oriente vers l'imputation ou l'entrepôt |
| STEP040 | PGVIRIMP | RG-08 (compte tenu), RG-09, RG-15. Débite et écrit l'historique |
| STEP045 | PGVIRPUR | Garde les virements utiles à RG-14, archive les autres |
| STEP050 | PGVIRBCL | Bouclage RG-20 |
| STEP060 | ICETOOL | Crée la nouvelle génération des fichiers permanents, seulement si tout est juste |
| STEP070 | PGVIRADS | RG-18 et RG-19 : pacs.008 et pain.002 |

Sur le poste, dans Docker et en intégration continue, ces étapes sont enchaînées par `virsepa.chaine` (Python). Le JCL est une référence, jamais exécutée sur z/OS (ADR 0005).

Les contrôles unitaires sont des sous-programmes sans accès fichier : SPVIRIBA (IBAN), SPVIRBIC (BIC), SPVIRMNT (montant), SPVIRCAR (jeu de caractères), SPVIRDAT (date réelle et numéro de jour).

### Codes retour

| Code | Signification | Suite |
| --- | --- | --- |
| 0 | Normal | La chaîne continue |
| 4 | Rejets présents, ou virement réglé en retard | La chaîne continue |
| 12 | Erreur technique : fichier absent, coupé, donnée illisible, panne d'écriture, programme planté | La chaîne s'arrête, rien n'est validé |
| 16 | Bouclage faux | La chaîne s'arrête, rien n'est validé |

Tout autre code rendu par un programme est traité comme 12 (ADR 0008).

### Reprise après incident

- **Avant STEP060** : relancer le job entier. Les fichiers permanents n'ont pas bougé.
- **Dans STEP070** : relancer cette étape seule. Elle relit la génération du jour et redonne les mêmes messages, à l'octet près.
- Deux passages ne peuvent pas tourner en même temps sur le même état.
- Une date de traitement antérieure au dernier passage, ou hors du calendrier, est refusée (code 12).

### Capacités

Une table pleine rend 12 : aucun enregistrement n'est ignoré.

| Table en mémoire | Capacité | Programme |
| --- | --- | --- |
| Table des jours du calendrier | 4 000 | PGVIRCTL |
| Table des remises reçues sur la période de RG-02 | 5 000 | PGVIRCTL |
| Table des virements comparés par RG-14 | 20 000 | PGVIRCTL |
| Table des comptes | 20 000 | PGVIRIMP |

## 5. Règles de gestion

Vingt-deux règles, chacune rattachée à sa source. « Choix projet » signale que le texte officiel laisse la décision à la banque.

| RG | Niveau | Règle | Si elle n'est pas respectée | Source |
| --- | --- | --- | --- | --- |
| RG-01 | Fichier | Le fichier est conforme au schéma de l'EPC pour le pain.001.001.09, sans DTD | Rejet du fichier entier, FF01 | R2, R3, ADR 0004 et 0008 |
| RG-02 | Fichier | MsgId unique pour l'émetteur pendant la période de conservation. L'émetteur est le compte débité du premier lot reçu | Rejet de la remise entière, AM05 | R2, R3 ; durée et émetteur : choix projet, ADR 0006 et 0010 |
| RG-03 | Lot | NbOfTxs et CtrlSum égaux au nombre et à la somme des virements, pour chaque lot et pour la remise | Rejet du lot, ou de la remise si l'écart est dans l'en-tête : AM19 (nombre) ou AM16 (somme) pour la remise, AM20 (nombre) ou AM17 (somme) pour le lot | R2, R10, ADR 0014 ; rejet du lot : choix projet |
| RG-04 | Lot | PmtMtd = TRF ; SvcLvl = SEPA ; ChrgBr = SLEV s'il est présent. Assuré par le schéma | Rejet de la remise, FF01 | R2, ADR 0004 |
| RG-05 | Virement | Devise EUR uniquement | AM03 | R1 § 2.4, R2, R10 |
| RG-06 | Virement | Montant de 0,01 à 999 999 999,99 euros, deux décimales au plus. Assuré par le schéma ; SPVIRMNT en seconde barrière | Rejet de la remise, FF01. Seconde barrière : AM01 si zéro, AM02 au-delà du maximum, FF01 au-delà de deux décimales | R1 AT-T002, R2, R10 ; FF01 : choix projet |
| RG-07 | Virement | IBAN du bénéficiaire valide : pays du registre, longueur et structure du pays, clé ISO 7064 MOD 97-10 | AC01 | R1 § 4.3.1 et § 5.7, R5, R3 |
| RG-08 | Virement | IBAN du donneur d'ordre valide (mêmes contrôles) et tenu par la banque | AC01 | R1 AT-D001, R5, R3 |
| RG-09 | Virement | Compte du donneur d'ordre ouvert et non bloqué | AC04 (clos), AC06 (bloqué) | R3 pour les définitions ; R2 § 2.2.2 autorise ces codes |
| RG-10 | Virement | BIC, s'il est fourni, de 8 ou 11 caractères au format ISO 9362. Assuré par le schéma ; SPVIRBIC en seconde barrière | Rejet de la remise, FF01. Seconde barrière : RC01 | R2 § 1.5.1, R3 |
| RG-11 | Virement | Noms du donneur d'ordre et du bénéficiaire présents, 70 caractères au plus. Assuré par le schéma ; PGVIRCTL en seconde barrière | Rejet de la remise, FF01. Seconde barrière : RR02 (donneur d'ordre), RR03 (bénéficiaire) | R2, R3 |
| RG-12 | Virement | Jeu de caractères latin restreint dans les références, les noms, le motif et chaque zone d'adresse. Une référence ne commence ni ne finit par « / » et ne contient pas « // » | FF01 | R2 § 1.4 ; FF01 : choix projet ; ADR 0009 |
| RG-13 | Virement | EndToEndId présent, 35 caractères au plus ; un seul motif non structuré, 140 caractères au plus. Longueurs assurées par le schéma ; PGVIRCTL refuse aussi un EndToEndId fait d'espaces | FF01, pour la remise ou pour le virement | R1 AT-T009 et AT-T014, R2 |
| RG-14 | Virement | Pas de doublon : même compte débité, EndToEndId, montant et IBAN du bénéficiaire déjà acceptés dans la période de recherche, dans l'entrepôt ou plus tôt dans la même remise | AM05 | R3 ; critères et durée : choix projet, ADR 0006 et 0008 |
| RG-15 | Imputation | Solde disponible (solde + découvert autorisé) supérieur ou égal au montant. Les virements entreposés sont débités avant la remise du jour, les plus anciens d'abord ; dans une remise, l'ordre est celui du fichier | AM04 | R10, R2 § 2.2.2 ; ordre : choix projet, ADR 0012 |
| RG-16 | Dates | Date demandée passée ou du jour : exécution le jour de traitement. Jour non ouvrable de T2 : jour ouvrable suivant. Date future : entreposage. Date au-delà de l'horizon : rejet. Date impossible, que le schéma exclut à la réception : donnée abîmée, la chaîne s'arrête (code 12) | DT01 (horizon dépassé) | R1 § 4.2.1, R8, R13 ; entreposage et horizon : choix projet, ADR 0006 |
| RG-17 | Virement | Adresse, si fournie : structurée ou hybride, avec ville et pays. Non structurée : acceptée avant la date de fin paramétrée, refusée à partir de ce jour-là ; toujours acceptée si la date est à zéro | RR02 (donneur d'ordre), RR03 (bénéficiaire) | R1 AT-P005 et AT-E004, R2, R9, R3 |
| RG-18 | Émission | Date de règlement = date d'exécution, un jour ouvrable de T2, jamais avant la date demandée. La banque du bénéficiaire est créditée au plus tard à la fin du jour ouvrable suivant la réception de l'ordre | Date incohérente : code 12, aucun message émis. Virement entreposé réglé après son échéance : émis, avec une alerte et le code 4 | R1 § 4.2.3, R8, R11, ADR 0007 et 0008 |
| RG-19 | Compte rendu | Un pain.002 par remise qui a des rejets, aucun sinon. Statut RJCT et code motif obligatoires ; références du client rendues à l'identique, espaces de bord compris | Message invalide : code 12, aucun message émis | R2 § 2.2, ADR 0007 et 0012 |
| RG-20 | Contrôle | Bouclage, en nombre et en montant (détail ci-dessous) | Code 16, arrêt de la chaîne | Choix projet, ADR 0008, 0011 et 0012 |
| RG-21 | Reprise | La relance d'un traitement interrompu, ou d'une remise déjà traitée, ne produit aucune seconde imputation | Pas de rejet propre : les générations protègent la relance, RG-02 et RG-14 la remise renvoyée | Choix projet, ADR 0005 |
| RG-22 | Virement | Si le client ne donne que l'IBAN, le BIC de la banque du bénéficiaire se déduit de l'annuaire. Un BIC fourni a priorité | RC04, avant tout débit | R6 art. 5 § 7, R4, R10, ADR 0007 et 0014 |

### Ordre des contrôles

Un virement reçoit un seul code : celui de la première règle non respectée, dans l'ordre où la chaîne les applique.

1. **Adaptateur d'entrée** : RG-01, RG-03, RG-22.
2. **PGVIRCTL** : RG-02 pour la remise, puis pour chaque virement RG-05, RG-06, RG-07, RG-08 (format), RG-10, RG-11, RG-12, RG-13, RG-14, RG-16, RG-17.
3. **PGVIRIMP** : RG-08 (compte tenu), RG-09, RG-15.

Un virement entreposé repasse chaque jour tous les contrôles de PGVIRCTL, sauf RG-02 et RG-14, faits à sa réception.

### Précisions

- **RG-02** : une remise rejetée en entier par RG-03 ou RG-22 est retenue ; le client doit la renvoyer sous un nouveau `MsgId`. Un fichier rejeté par RG-01 n'est pas retenu : il peut être corrigé et renvoyé sous le même.
- **RG-02 et RG-14** : les références se comparent sans leurs espaces de bord. Un espace ajouté ne cache pas un doublon.
- **RG-14** : d'un jour à l'autre, un virement rejeté peut être présenté de nouveau. Dans la même remise, le jumeau d'un virement rejeté faute de provision est rejeté AM05.
- **RG-19** : un caractère hors du jeu de l'EPC est rendu « ? », à sa place, car le pain.002 est tenu au même jeu. Une référence illisible est rendue `NOTPROVIDED`. Un client ne reçoit jamais les références d'un autre.

### Détail du bouclage (RG-20)

Tout doit être égal, au centime près :

- virements reçus + entrepôt relu = virements entrés dans la chaîne + virements écartés par l'adaptateur ;
- entrepôt relu = entrepôt de la veille ;
- virements entrés = émis + rejetés + entreposés ;
- historique du jour = virements émis ;
- baisse totale des soldes = total émis, sans compte perdu ni ajouté ;
- historique de la veille et du jour = historique gardé + archive, à l'octet près.

Limite : deux erreurs qui se compensent exactement dans la même remise ne seraient pas vues par ces totaux.

## 6. Codes de rejet

Chaque rejet porte deux informations : le code ISO, destiné au client dans le pain.002, et le numéro de règle, destiné au support et aux tests. Dix-huit codes sont employés, quatre sont réservés.

Liste « EPC » : code prévu par R2 § 2.2.2. Liste « ISO » : autre code que R2 autorise quand la banque du donneur d'ordre rejette elle-même.

| Code | Définition ISO | Règles | Liste |
| --- | --- | --- | --- |
| FF01 | Invalid File Format | RG-01, RG-04, RG-06, RG-10, RG-11, RG-12, RG-13 | EPC |
| AM05 | Duplication | RG-02, RG-14 | EPC |
| AC01 | Incorrect Account Number | RG-07, RG-08 | EPC |
| RC01 | Bank Identifier Incorrect | RG-10 | EPC |
| RR02 | Missing Debtor Name Or Address | RG-11, RG-17 | EPC |
| RR03 | Missing Creditor Name Or Address | RG-11, RG-17 | EPC |
| AM01 | Zero Amount | RG-06 | ISO |
| AM02 | Not Allowed Amount | RG-06 | ISO |
| AM03 | Not Allowed Currency | RG-05 | ISO |
| AM04 | Insufficient Funds | RG-15 | ISO |
| AM16 | Invalid Group Control Sum | RG-03 | ISO |
| AM17 | Invalid Payment Info Control Sum | RG-03 | ISO |
| AM19 | Invalid Group Number Of Transactions | RG-03 | ISO |
| AM20 | Invalid Payment Info Number Of Transactions | RG-03 | ISO |
| RC04 | Invalid Creditor Bank Identifier | RG-22 | ISO |
| DT01 | Invalid Date | RG-16 | ISO |
| AC04 | Closed Account Number | RG-09 | ISO (l'EPC le réserve aux retours) |
| AC06 | Blocked Account | RG-09 | ISO (l'EPC le réserve aux retours) |
| AG02 | Invalid Bank Operation Code. Le schéma rejette déjà tout service autre que SEPA | Réservé | EPC |
| MS03 | Not Specified Reason Agent Generated. Cas où la loi interdit un code précis | Réservé | EPC |
| RR04 | Regulatory Reason. Filtrage hors périmètre | Réservé | EPC |
| TM01 | Invalid Cut Off Time. Heure limite hors périmètre | Réservé | EPC |

En seconde barrière, AM01, AM02, RR02 et RR03 pour RG-11, et RC01 pour RG-10, ne peuvent pas sortir tant que l'entrée est validée par le schéma de l'EPC. Ils serviraient si les virements arrivaient par un autre canal (ADR 0004).

## 7. Formats de données

Les dispositions sont définies une seule fois, dans `src/python/virsepa/enregistrements.py`. Les copybooks COBOL en sont générés. Les longueurs suivent les limites de l'EPC. Texte sur un octet par caractère ; montants en zoné non signé, soldes avec signe en tête séparé.

### Enregistrements

| Copybook | Longueur | Contenu |
| --- | --- | --- |
| CPVIRTRN | 2 000 | Un virement, avec les données de sa remise et de son lot |
| CPVIRREJ | 200 | Un rejet : références d'origine, niveau (F fichier, L lot, T virement), code ISO, règle, montant, nombre, origine, compte débité |
| CPVIRCPT | 150 | Un compte : IBAN, statut (O ouvert, C clos, B bloqué), solde, découvert autorisé, titulaire. Trié par IBAN |
| CPVIRHIS | 200 | Un virement imputé : références, comptes, montant, solde avant et après, dates |
| CPVIRMSG | 80 | Une remise déjà reçue : MsgId, émetteur, date de réception |
| CPVIRRCU | 100 | La remise du jour : MsgId, émetteur, nombre et total reçus |
| CPVIRCAL | 10 | Un jour du calendrier, ouvrable ou non |
| CPVIRPRM | 80 | Les paramètres du jour |

### Fichiers permanents (une génération)

| Fichier | Copybook | Contenu |
| --- | --- | --- |
| VIRCPT | CPVIRCPT | Comptes des donneurs d'ordre |
| VIRHIS | CPVIRHIS | Virements imputés, sur la période de RG-14 |
| VIRHISA | CPVIRHIS | Virements sortis de l'historique ce jour-là. **Archive légale : à conserver** (R12, ADR 0011) |
| VIRMSG | CPVIRMSG | Remises reçues, sur la période de RG-02 |
| VIRATT | CPVIRTRN | Entrepôt |
| VIREMI | CPVIRTRN | Virements émis du jour, entrée de STEP070 |
| VIRREJ | CPVIRREJ | Rejets du jour, entrée de STEP070 |
| VIRCAL | CPVIRCAL | Calendrier de T2, un enregistrement par jour, sans trou |
| VIRPRM | CPVIRPRM | Paramètres |

S'y ajoute l'annuaire des banques `data/ref/VIRBQE.csv` (IBAN → BIC), fichier de référence hors génération.

### Paramètres (VIRPRM)

| Zone | Valeur de départ | Rôle |
| --- | --- | --- |
| PRM-DATE-TRT | Date du jour | Date de traitement, fournie par l'ordonnanceur |
| PRM-FIN-ADR-NS | 0 | Premier jour où une adresse non structurée est refusée ; 0 tant que l'EPC ne l'a pas fixé (RG-17) |
| PRM-DUREE-MSG | 30 | Jours de conservation des MsgId (RG-02) |
| PRM-DUREE-DOUBLON | 30 | Jours de recherche des doublons, et de conservation dans VIRHIS (RG-14) |
| PRM-HORIZON | 365 | Jours maximaux d'entreposage (RG-16) |

### Enregistrement VIRTRN

`TRN-FORMAT` vaut `0002`. Un enregistrement sans cette marque est refusé (code 12). Un entrepôt créé par une version 0.4.x se convertit avec `virsepa.reprise` (ADR 0009).

Les zones `-BORDS` portent le nombre d'espaces de début et de fin d'une référence, sur deux chiffres chacun ; à blanc, il n'y en a pas (ADR 0012).

| Position | Zone | PIC | Élément du pain.001 ou rôle |
| --- | --- | --- | --- |
| 1-35 | TRN-MSG-ID | X(35) | `GrpHdr/MsgId` |
| 36-70 | TRN-PMTINF-ID | X(35) | `PmtInf/PmtInfId` |
| 71-77 | TRN-SEQ | 9(7) | Rang du virement dans le fichier |
| 78-80 | TRN-PMT-MTD | X(3) | `PmtInf/PmtMtd` |
| 81-84 | TRN-SVC-LVL | X(4) | `PmtTpInf/SvcLvl/Cd` |
| 85-88 | TRN-CHRG-BR | X(4) | `ChrgBr` |
| 89-96 | TRN-REQ-DATE | 9(8) | `ReqdExctnDt/Dt`, AAAAMMJJ |
| 97-166 | TRN-DBTR-NAME | X(70) | `Dbtr/Nm` |
| 167 | TRN-DBTR-ADR-TYP | X(1) | S structurée, H hybride, U non structurée, espace si absente |
| 168-202 | TRN-DBTR-TOWN | X(35) | `Dbtr/PstlAdr/TwnNm` |
| 203-204 | TRN-DBTR-CTRY | X(2) | `Dbtr/PstlAdr/Ctry` |
| 205-238 | TRN-DBTR-IBAN | X(34) | `DbtrAcct/Id/IBAN` |
| 239-249 | TRN-DBTR-BIC | X(11) | `DbtrAgt/FinInstnId/BICFI` |
| 250-284 | TRN-E2E-ID | X(35) | `PmtId/EndToEndId` |
| 285-287 | TRN-CCY | X(3) | `InstdAmt/@Ccy` |
| 288-298 | TRN-AMOUNT | 9(9)V9(2) | `InstdAmt` |
| 299-309 | TRN-CDTR-BIC | X(11) | `CdtrAgt/FinInstnId/BICFI` |
| 310-379 | TRN-CDTR-NAME | X(70) | `Cdtr/Nm` |
| 380 | TRN-CDTR-ADR-TYP | X(1) | Comme TRN-DBTR-ADR-TYP |
| 381-415 | TRN-CDTR-TOWN | X(35) | `Cdtr/PstlAdr/TwnNm` |
| 416-417 | TRN-CDTR-CTRY | X(2) | `Cdtr/PstlAdr/Ctry` |
| 418-451 | TRN-CDTR-IBAN | X(34) | `CdtrAcct/Id/IBAN` |
| 452-591 | TRN-RMT-USTRD | X(140) | `RmtInf/Ustrd` |
| 592-593 | TRN-RMT-COUNT | 9(2) | Nombre de `Ustrd` reçus |
| 594 | TRN-AMT-FLAG | X(1) | D plus de 2 décimales, O dépassement, espace sinon |
| 595 | TRN-NOM-FLAG | X(1) | D ou C : nom du donneur ou du bénéficiaire de plus de 70 caractères |
| 596 | TRN-ORIGINE | X(1) | R remise du jour, E sortie d'entrepôt |
| 597-604 | TRN-DATE-EXEC | 9(8) | Date d'exécution retenue (RG-16), AAAAMMJJ |
| 605-608 | TRN-FORMAT | X(4) | Marque de format, `0002` |
| 609-678 | TRN-DBTR-DEPT | X(70) | `Dbtr/PstlAdr/Dept` |
| 679-748 | TRN-DBTR-SUB-DEPT | X(70) | `Dbtr/PstlAdr/SubDept` |
| 749-818 | TRN-DBTR-STREET | X(70) | `Dbtr/PstlAdr/StrtNm` |
| 819-834 | TRN-DBTR-BLDG-NB | X(16) | `Dbtr/PstlAdr/BldgNb` |
| 835-869 | TRN-DBTR-BLDG-NAME | X(35) | `Dbtr/PstlAdr/BldgNm` |
| 870-939 | TRN-DBTR-FLOOR | X(70) | `Dbtr/PstlAdr/Flr` |
| 940-955 | TRN-DBTR-PO-BOX | X(16) | `Dbtr/PstlAdr/PstBx` |
| 956-1025 | TRN-DBTR-ROOM | X(70) | `Dbtr/PstlAdr/Room` |
| 1026-1041 | TRN-DBTR-POST-CD | X(16) | `Dbtr/PstlAdr/PstCd` |
| 1042-1076 | TRN-DBTR-TOWN-LOC | X(35) | `Dbtr/PstlAdr/TwnLctnNm` |
| 1077-1111 | TRN-DBTR-DISTRICT | X(35) | `Dbtr/PstlAdr/DstrctNm` |
| 1112-1146 | TRN-DBTR-CTRY-SUB | X(35) | `Dbtr/PstlAdr/CtrySubDvsn` |
| 1147-1216 | TRN-DBTR-ADR-LINE-1 | X(70) | `Dbtr/PstlAdr/AdrLine`, 1re ligne |
| 1217-1286 | TRN-DBTR-ADR-LINE-2 | X(70) | `Dbtr/PstlAdr/AdrLine`, 2e ligne |
| 1287-1356 | TRN-CDTR-DEPT | X(70) | `Cdtr/PstlAdr/Dept` |
| 1357-1426 | TRN-CDTR-SUB-DEPT | X(70) | `Cdtr/PstlAdr/SubDept` |
| 1427-1496 | TRN-CDTR-STREET | X(70) | `Cdtr/PstlAdr/StrtNm` |
| 1497-1512 | TRN-CDTR-BLDG-NB | X(16) | `Cdtr/PstlAdr/BldgNb` |
| 1513-1547 | TRN-CDTR-BLDG-NAME | X(35) | `Cdtr/PstlAdr/BldgNm` |
| 1548-1617 | TRN-CDTR-FLOOR | X(70) | `Cdtr/PstlAdr/Flr` |
| 1618-1633 | TRN-CDTR-PO-BOX | X(16) | `Cdtr/PstlAdr/PstBx` |
| 1634-1703 | TRN-CDTR-ROOM | X(70) | `Cdtr/PstlAdr/Room` |
| 1704-1719 | TRN-CDTR-POST-CD | X(16) | `Cdtr/PstlAdr/PstCd` |
| 1720-1754 | TRN-CDTR-TOWN-LOC | X(35) | `Cdtr/PstlAdr/TwnLctnNm` |
| 1755-1789 | TRN-CDTR-DISTRICT | X(35) | `Cdtr/PstlAdr/DstrctNm` |
| 1790-1824 | TRN-CDTR-CTRY-SUB | X(35) | `Cdtr/PstlAdr/CtrySubDvsn` |
| 1825-1894 | TRN-CDTR-ADR-LINE-1 | X(70) | `Cdtr/PstlAdr/AdrLine`, 1re ligne |
| 1895-1964 | TRN-CDTR-ADR-LINE-2 | X(70) | `Cdtr/PstlAdr/AdrLine`, 2e ligne |
| 1965-1968 | TRN-MSG-ID-BORDS | X(4) | Espaces de bord de `MsgId` |
| 1969-1972 | TRN-PMTINF-ID-BORDS | X(4) | Espaces de bord de `PmtInfId` |
| 1973-1976 | TRN-E2E-ID-BORDS | X(4) | Espaces de bord de `EndToEndId` |
| 1977-2000 | FILLER | X(24) | Réserve |

Le montant maximal du rulebook, 999 999 999,99 euros, est exactement la capacité d'une zone `PIC 9(9)V9(2)`. L'adaptateur signale en `TRN-AMT-FLAG` et `TRN-NOM-FLAG` ce qu'une zone ne peut pas porter, au lieu de tronquer.

### Messages de sortie

- **pacs.008.001.08** : un message par jour de traitement qui a des virements émis, réglé en compensation (`CLRG`).
- **pain.002.001.10** : un message par remise qui a des rejets. Les rejets de virements entreposés donnent un compte rendu par compte débité.
- Tous sont validés contre leur schéma avant d'être écrits. STEP070 écrit tous les messages du jour ou aucun.
- Le numéro de génération entre dans leurs identifiants : deux passages le même jour ne produisent pas deux messages de même identifiant.

## 8. Critères d'acceptation

Chaque règle est couverte par au moins un test étiqueté par son numéro. Les scénarios Gherkin en français, dans `specs/*.feature`, sont les critères lisibles par le métier. RG-04, RG-11, RG-13 et RG-17 n'ont pas de scénario : elles sont couvertes par des tests Python.

Aucun test n'est anonyme. Un scénario Gherkin et un cas de test COBOL citent toujours une règle. Un test Python cite une règle avec `regle("RG-xx")`, ou donne sa raison d'être avec `technique("raison")` : format de fichier, norme de codage, outil d'essai. Il ne peut pas faire les deux.

La correspondance entre règles et tests est dans la [matrice de traçabilité](tracabilite.md), produite par `make trace`. Les scénarios ne sont pas recopiés ici, pour n'avoir qu'une seule version de chacun.

## 9. Méthode et outillage

1. **Spécifier** : la règle est écrite ici avec sa source, puis dans `specs/regles.csv`.
2. **Rouge** : le test est écrit et échoue.
3. **Vert** : le code minimal qui le fait passer.
4. **Remanier** : le code est nettoyé, les tests restent verts.
5. **Tracer** : une règle livrée sans test, un test qui cite une règle inconnue, ou un test sans règle ni raison technique, fait échouer l'intégration continue.
6. **Livrer** : PR, CI verte, étiquette, recette, puis production après approbation ([processus de livraison](CONTRIBUER.md)).

| Besoin | Outil |
| --- | --- |
| Compilation COBOL | GnuCOBOL 3.x, `-std=ibm-strict -Wall -debug` ; un avertissement fait échouer la construction |
| Tests unitaires COBOL | Programmes de test natifs, préfixe UT |
| Critères d'acceptation | behave, Gherkin en français |
| Tests de propriétés et de la chaîne | pytest, Hypothesis |
| Adaptateurs ISO 20022 | Python 3.13, lxml |
| Intégration continue et livraison | GitHub Actions, GitHub Container Registry |
| Environnement reproductible | Docker |

Critères de qualité : aucun avertissement de compilation ; toutes les règles testées ; bouclage à chaque exécution ; aucun accès fichier dans les modules de contrôle ; données entièrement synthétiques ; code conforme aux [normes de codage](NORMES_CODAGE.md).

## 10. Lots et versions

| Lot | Contenu | Version |
| --- | --- | --- |
| 0 | Dossier de spécifications 1.0 | — |
| 1 | Socle, sous-programmes SPVIRIBA, SPVIRBIC, SPVIRMNT, SPVIRCAR | 0.1.0 |
| 2 | Adaptateur d'entrée, générateur de remises | 0.2.0 |
| 3 | Moteur PGVIRCTL, PGVIRIMP, PGVIRBCL, chaîne de nuit | 0.3.0 |
| 4 | Sorties pacs.008 et pain.002, RG-22 ; puis correctifs | 0.4.0 à 0.4.2 |
| 5 | Adresse complète, remises retenues, purge et archivage | 0.5.0 |
| — | Écarts avec ce dossier : RG-12, RG-15, RG-19, RG-20 | 0.5.1 |
| — | Noms des composants (ADR 0013), contrôle des dates, vérification avec Visual COBOL | 0.5.2 |
| — | Codes de rejet plus précis : RG-03, RG-22 (ADR 0014) | 0.6.0 |

Les rapports de tests sont dans `docs/rapports/`, le détail des versions dans le [journal des modifications](../CHANGELOG.md).

## 11. Points ouverts

La version 1.0 prévoyait six travaux. Cinq ont été faits le 23/12/2026 :

- compilation avec Visual COBOL : résultats et écarts dans l'ADR 0002, à refaire à chaque lot ;
- liste ISO des codes (R10) : tous les codes de la section 6 y figurent, en vigueur ; ceux de RG-03 et RG-22 ont été remplacés par des codes plus précis (ADR 0014) ;
- annexe IV du rulebook v1.2 (R1) : aucun effet sur les règles ;
- registre IBAN (R5) : 89 pays comparés, longueur et structure, aucun écart ;
- tests sans règle : refusés par l'intégration continue (section 8).

Reste la vérification du bénéficiaire, dont seule l'analyse d'impact est faite.

| Sujet | Situation | Suite |
| --- | --- | --- |
| Vérification du bénéficiaire (R7, R14 à R17) | Obligatoire depuis le 09/10/2025, absente de la chaîne. [Analyse d'impact](analyses/VERIFICATION_BENEFICIAIRE.md) faite : la vérification suit le dépôt de la remise, donc en amont de la chaîne de nuit | Service de vérification dans un périmètre à part ; ici, une règle qui applique les décisions et rejette les virements écartés |
| z/OS | Aucun JCL exécuté | Trouver un environnement |
| Fin des adresses non structurées | Date non fixée par l'EPC | Mettre à jour `PRM-FIN-ADR-NS` à sa publication |
| Date de traitement fausse mais présente au calendrier | Acceptée : la chaîne fait confiance à l'ordonnanceur | À traiter avec l'ordonnancement |
| Destruction des archives au terme légal | Non automatisée | À traiter avec l'archivage de la banque |

## 12. Décisions et conventions

### Décisions du responsable du projet

| Date | Sujet | Décision |
| --- | --- | --- |
| 02/12/2026 | Principe | Trancher comme dans une banque réelle. Les durées et l'horizon sont des paramètres, jamais des constantes |
| 02/12/2026 | RG-03 | Rejet du lot entier : la banque n'exécute pas une partie d'un lot dont le client a mal déclaré le contenu |
| 02/12/2026 | RG-16 | Un ordre à date future est conservé et exécuté à sa date |
| 02/12/2026 | Nom | BANCAIRE-VIR ; code application VIR |
| 23/12/2026 | RG-20 | Un bouclage faux rend 16 |
| 23/12/2026 | RG-17 | Une adresse non structurée est refusée dès le jour de la date de fin |
| 23/12/2026 | RG-15 | Les virements entreposés passent avant la remise du jour |
| 23/12/2026 | RG-06 | Un montant nul rejette la remise, FF01 |
| 23/12/2026 | RG-03, RG-22 | Le code ISO le plus précis que la chaîne puisse établir |

Les décisions d'architecture et d'interprétation sont dans les ADR 0001 à 0014.

### Conventions de nommage

| Objet | Règle | Exemples |
| --- | --- | --- |
| Composant | Type (2) + application (3) + objet (3) : 8 caractères (ADR 0013) | PGVIRCTL |
| Code application | Trigramme | VIR |
| Programme principal | PG, lancé par un JCL | PGVIRCTL |
| Sous-programme | SP, lancé par un `CALL` | SPVIRIBA |
| Copie d'interface | CP + les 6 caractères du sous-programme | CPVIRIBA |
| Copie d'enregistrement ou de table | CP + le nom de la donnée | CPVIRTRN, CPVIRIBT |
| Test unitaire | UT + les 6 caractères du sous-programme testé | UTVIRIBA |
| Procédure stockée Db2 | PS, réservé | |
| Fichier z/OS | `<env>.VIR.SCT.<objet>`, qualifiants de 8 caractères au plus, 44 au total | RECE.VIR.SCT.VIRCPT(0) |
| Environnement | DEVL développement, RECE recette, PROD production | |
| Job | VIR + type + numéro | VIRJ0100, VIRJ0090 |

### Données de test

- **Banque** : établissement fictif, BIC de test TRNVFRP0.
- **IBAN** : exemples publiés dans le registre et IBAN générés avec une clé juste ; aucun compte réel.
- **Clients** : raisons sociales et noms inventés ; aucune donnée réelle.
- **Annuaire des banques** : BIC de test uniquement (ADR 0007).

## 13. Écarts avec la version 1.0

| Sujet | Version 1.0 | Version 2.0 |
| --- | --- | --- |
| Règles | 21 | 22 : ajout de RG-22, BIC déduit de l'IBAN |
| Chaîne | 6 étapes, 3 programmes COBOL | 8 étapes, 4 programmes COBOL ; ajout de la purge et des sorties |
| Ordre des contrôles | Ordre du tableau des règles | Ordre d'exécution, écrit en section 5 |
| RG-02 | Remises parvenues au moteur | Toute remise conforme au schéma, même rejetée à l'entrée |
| RG-12 | Zones non précisées | Références, noms, motif et toute l'adresse |
| RG-14 | Virements acceptés dans les 30 jours | Entrepôt compris |
| RG-15 | Ordre du fichier | Entrepôt d'abord, puis ordre du fichier |
| RG-17 | Acceptée « jusqu'à » une date | Refusée dès ce jour |
| RG-18 | Tout écart bloque | Un retard est émis avec une alerte ; une date incohérente bloque |
| RG-20 | Reçus = acceptés + rejetés + en attente | Même contrôle dès la réception, plus comptes, historique, entrepôt et purge |
| Codes retour | 0, 4, 8, 12 et plus | 0, 4, 12, 16 |
| VIRTRN | 610 octets, ville et pays seuls | 2 000 octets, adresse complète |
| VIRREJ | 150 octets | 200 octets |
| Fichiers | — | Ajout de VIRRCU, VIRHISA et de l'annuaire VIRBQE |
| Lot 5 | Dossier technique, analyse d'impact, page du site | Adresse complète, remises retenues, purge. L'analyse d'impact est un point ouvert ; la page du site n'est pas faite |
