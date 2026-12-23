# ADR 0006 — Choix d'interprétation des règles du moteur (lot 3)

- Date : 02/12/2026
- Statut : accepté ; RG-14 complétée par l'ADR 0008 (doublon d'un virement entreposé), RG-02 par l'ADR 0010 (remises rejetées à l'entrée), RG-15 par l'ADR 0012 (ordre de passage)

## Contexte

Le rulebook SCT de l'EPC fixe le format et les délais des virements entre banques. Il laisse à chaque banque la façon de détecter une remise reçue deux fois, un virement en double, ou de traiter une date d'exécution trop lointaine. Les règles RG-02, RG-14, RG-16 et RG-17 du dossier de spécifications demandaient donc des choix de projet. Les voici, avec le code ISO 20022 retenu (External Code Sets).

## Décisions

| Règle | Choix | Code |
| --- | --- | --- |
| RG-02 | Une remise est « la même » si son `MsgId` a déjà été reçu du même émetteur pendant la période de conservation (30 jours, paramètre `PRM-DUREE-MSG`). L'émetteur retenu est le compte débité du premier lot : le fichier ne porte pas d'identifiant de contrat d'émission, que seule une vraie banque attribuerait. Toute la remise est rejetée par un seul rejet de niveau F, qui porte le nombre et le total des virements écartés. | AM05 |
| RG-14 | Un virement est en double si le même compte débité, le même `EndToEndId`, le même montant et le même compte crédité ont déjà été acceptés pendant la période de recherche (30 jours, `PRM-DUREE-DOUBLON`). La recherche couvre l'historique et les virements acceptés plus tôt dans la même remise. | AM05 |
| RG-16 | Date demandée passée ou du jour : exécution le jour de traitement. Jour fermé de T2 : jour ouvrable suivant. Date au-delà de l'horizon d'entreposage (365 jours, `PRM-HORIZON`) : rejet. Une date hors du calendrier chargé est une erreur d'exploitation (RC 12), pas un rejet client. | DT01 |
| RG-17 | Adresse structurée ou hybride sans ville ou sans pays : rejet. Adresse non structurée : acceptée tant que la date de fin n'est pas paramétrée (`PRM-FIN-ADR-NS` à 0). La date de fin a changé deux fois : 22/11/2026 dans la version 1.0 du rulebook SCT 2025, 15/11/2026 dans la version 1.1, puis reportée sans date en septembre 2026 (version 1.2). Elle sera saisie en paramètre quand l'EPC la publiera. | RR02 (donneur), RR03 (bénéficiaire) |

Ordre des contrôles dans VIRCTL : la première règle en échec fixe le motif du rejet, dans l'ordre RG-05, RG-06, RG-07, RG-08, RG-10, RG-11, RG-12, RG-13, RG-14, RG-16, RG-17. Les règles qui demandent le fichier des comptes (RG-08 pour le compte tenu, RG-09, RG-15) sont appliquées ensuite par VIRIMP.

## Conséquences

- Le rejet d'une remise en double ne détaille pas chaque virement : le pain.002 du lot 4 rendra un statut de groupe RJCT.
- La table des doublons du jour reçoit les virements dès que VIRCTL les accepte, avant l'imputation. Si un virement est ensuite rejeté par VIRIMP (provision insuffisante, par exemple), son jumeau placé plus loin dans la même remise est rejeté AM05. Le lendemain, en revanche, il peut être présenté de nouveau : seul l'historique des virements imputés (VIRHIS) sert à la recherche entre les jours.
- Les jours fériés français qui ne sont pas des jours de fermeture de T2 (14 juillet, Ascension…) restent ouvrables pour la chaîne, comme pour le règlement interbancaire.
