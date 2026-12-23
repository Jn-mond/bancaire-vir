# ADR 0007 — Sorties ISO 20022 (pacs.008, pain.002) et BIC déduit de l'IBAN

- Date : 21/12/2026
- Statut : accepté ; décision 4 modifiée par l'ADR 0008 (un entreposé en retard est émis avec une alerte) ; limite d'adresse levée par l'ADR 0009 ; limite de RG-02 (décision 5) levée par l'ADR 0010 ; rejets de RG-01, RG-03 et RG-22 inclus dans le bouclage par l'ADR 0012

## Contexte

Le lot 4 ferme la chaîne : les virements débités doivent partir vers le système de compensation (pacs.008.001.08, guide EPC115-06 2025) et le client doit apprendre ce qui a été rejeté (pain.002.001.10, guide EPC132-08 2025). Le dossier de spécifications n'est pas sur le poste de travail du lot 4 : RG-18 et RG-19 sont précisées ici à partir de leur libellé (`specs/regles.csv`), des guides de l'EPC et des textes européens.

L'analyse des schémas a fait apparaître deux contraintes :

1. Le pacs.008 de l'EPC **exige** le BIC de la banque du bénéficiaire (`CdtrAgt/FinInstnId/BICFI`, 1..1), alors que le pain.001 permet au client de ne donner que l'IBAN : c'est la règle « IBAN seul » du règlement (UE) 260/2012, art. 5, paragraphe 7. La banque du donneur d'ordre doit donc trouver ce BIC elle-même.
2. Le pain.002 de l'EPC n'admet qu'un statut, RJCT, au niveau de la remise (`GrpSts`), du lot (`PmtInfSts`) ou du virement (`TxSts`). Il n'y a ni ACCP ni PART : un compte rendu ne sert qu'à signaler des rejets.

## Décisions

1. **STEP070, adaptateur de sortie en Python** (`virsepa.sorties`, programme VIRADPAC du JCL), dans la logique de l'ADR 0001 : le moteur COBOL ne voit pas de XML. Chaque message est validé contre le schéma de l'EPC avant d'être écrit ; un message invalide ou une incohérence de dates donne le code retour 12 et rien n'est écrit.
2. **L'étape lit la génération créée par STEP060**, qui range désormais les virements émis (`VIREMI.dat`) et les rejets du jour (`VIRREJ.dat`), comme les GDG `VIREMI(+1)` et `VIRREJ(+1)` du JCL. Après un incident dans STEP070, on relance cette étape seule (`sorties.emettre` ici ; sur z/OS, `RESTART=STEP070` avec le symbole `GEN=0`, car dans une nouvelle soumission la génération créée par STEP060 n'est plus `(+1)` mais `(0)`). Les messages ne dépendent que de la génération et de la date, heure de création comprise (21:30:00) : une relance redonne les mêmes octets. Relancer tout le job serait une erreur, puisque la remise serait alors rejetée comme déjà reçue (RG-02).
3. **RG-19, un pain.002 par remise rejetée en tout ou partie**, et aucun pour une remise entièrement acceptée :
   - rejet de niveau F (RG-01, RG-02, RG-03 en-tête) : `GrpSts` RJCT, avec le motif, le nombre et le total écartés, sans détail par virement ;
   - rejet de niveau L (RG-03 lot) : `PmtInfSts` RJCT pour ce lot ;
   - rejet de niveau T : `TxSts` RJCT pour chaque virement, avec `OrgnlEndToEndId` et le motif ISO, regroupés par lot. `OrgnlTxRef` n'est pas rempli : ses données ne sont pas dans VIRREJ, et l'`EndToEndId` suffit au client pour retrouver son virement.
   - L'émetteur du motif (`Orgtr`) est la banque, identifiée par son BIC. Un fichier illisible dont on n'a pas pu lire le `MsgId` est rapporté sous `NOTPROVIDED`.
   - Un virement entreposé rejeté plus tard (provision insuffisante le jour de l'échéance) donne un compte rendu ce jour-là. Plusieurs comptes rendus d'un même jour sont classés par identifiant de remise.
4. **RG-18, un pacs.008 par jour de traitement** pour les virements émis, réglés en compensation (`SttlmMtd` CLRG). La date de règlement interbancaire est la date d'exécution retenue par VIRCTL. L'adaptateur vérifie, pour chaque virement :
   - qu'elle est égale au jour de traitement et que c'est un jour ouvrable T2 ;
   - qu'elle n'est pas avant la date demandée par le client ;
   - pour un virement entreposé, qu'elle est le premier jour ouvrable à partir de l'échéance. Le moment de réception est alors la date convenue (directive (UE) 2015/2366, art. 78) ; régler plus tard serait un retard.

   La directive impose de créditer la banque du bénéficiaire au plus tard à la fin du jour ouvrable qui suit le moment de réception (art. 83, soit D+1). La chaîne fait D+0. L'heure limite de réception (cut-off) n'est pas modélisée : toute remise reçue le jour J est traitée la nuit de J.
5. **RG-22 (nouvelle règle), BIC déduit de l'IBAN.** L'annuaire synthétique `data/ref/VIRBQE.csv` associe un pays et un identifiant national de banque (positions du registre IBAN SWIFT) à un BIC. Il tient le rôle du fichier « IBAN Plus » de SWIFT dans une vraie banque. Le contrôle est fait **à la réception, avant tout débit**, par l'adaptateur d'entrée : un virement sans BIC, dont l'IBAN est bien formé mais dont la banque est absente de l'annuaire, est rejeté au niveau T avec le code RC01. Un IBAN mal formé n'est pas jugé ici : VIRCTL le rejettera AC01 (RG-07), comme avant. Un BIC donné par le client a priorité sur l'annuaire. Ce rejet ayant lieu avant VIRTRN, il n'entre pas dans le bouclage (RG-20), comme les rejets de RG-01 et RG-03. Pour la même raison, une remise dont **tous** les virements sont rejetés par RG-22 n'atteint pas VIRCTL : son `MsgId` n'est pas enregistré pour le contrôle des doublons (RG-02), et un nouvel envoi sous le même `MsgId` sera traité comme une remise nouvelle. C'est déjà le cas d'une remise rejetée en entier par RG-01 ou RG-03. Limite assumée : le client corrige et renvoie son fichier ; enregistrer le `MsgId` dès l'adaptateur demanderait de déplacer RG-02 hors du moteur COBOL, à réexaminer au lot 5.
6. **BIC de l'annuaire de test.** Tous les BIC de l'annuaire ont un 0 en deuxième position du code localité, ce qui en fait des BIC de test au sens d'ISO 9362. Les identifiants de banque des IBAN d'exemple utilisés par les tests y figurent ; les autres sont fictifs. Le générateur de remises ne tire que des banques de l'annuaire, et le compte du donneur d'ordre porte le code banque 30004 de la banque de démonstration (`TRNVFRP0`).

## Conséquences

- La remise de démonstration a changé, puisque le générateur tire désormais les banques dans l'annuaire. `make chaine-demo` prend la graine 39 : un lot émis le 03/12, un le 04/12, un le lundi 07/12 avec un rejet AM04, et donc un pain.002 ce jour-là.
- Les adresses portées dans le pacs.008 se limitent à ce que VIRTRN garde : ville et pays. La rue, le code postal et les lignes d'adresse du pain.001 sont perdus. Le règlement (UE) 2023/1113 (art. 5) n'exige pas l'adresse du donneur d'ordre entre banques de l'Union. La transporter complètement demanderait d'élargir VIRTRN ; ce point est noté pour le lot 5.
- `UltmtDbtr`, `UltmtCdtr`, `Purp`, la catégorie de paiement et le motif structuré ne sont pas transportés, VIRTRN ne les portant pas.
- Un virement vers un compte tenu par la banque de démonstration (« on-us ») part lui aussi en pacs.008 : il n'y a pas de circuit interne.
- Si une banque disparaissait de l'annuaire entre la réception et l'échéance d'un virement entreposé, STEP070 rendrait 12 (BIC introuvable). C'est une erreur d'exploitation, à corriger dans l'annuaire avant de relancer l'étape.
