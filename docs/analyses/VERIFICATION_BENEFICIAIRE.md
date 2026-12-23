# Analyse d'impact — Vérification du bénéficiaire

- Date : 23/12/2026
- Statut : validé par le responsable du projet le 23/12/2026
- Version analysée : 0.5.2
- Code modifié : aucun

## 1. Conclusion

1. **La vérification se fait en amont de la chaîne de nuit.** Elle doit commencer dès que le client dépose son fichier. La nuit, il est trop tard.
2. **Un nom qui ne concorde pas ne bloque pas le client.** Il décide lui-même, ou il a fixé d'avance par contrat ce que la banque exécute sans le consulter.
3. **La chaîne a besoin d'une nouvelle règle** : n'exécuter un virement que si la vérification et la décision du client l'autorisent. Les autres sont rejetés avant tout débit.
4. **La renonciation est étroite** : client non consommateur, et fichier d'au moins deux virements.
5. **Dans l'état actuel, une banque réelle de la zone euro ne pourrait pas exploiter cette chaîne seule.** Pour la banque démo, aucun client réel n'est concerné.

## 2. Textes

| Code | Texte | Ce qui a été lu le 23/12/2026 |
| --- | --- | --- |
| R7 | Règlement (UE) 2024/886, qui insère l'article 5 quater dans le règlement (UE) n° 260/2012 | L'article entier, dans le texte officiel français |
| R14 | Verification Of Payee Scheme Rulebook (EPC218-23) | v1.1, en vigueur depuis le 20/09/2026 : sections 1.3, 1.4, 3.2.1, 3.3.2 et 4.7, et liste des changements |
| R15 | Guides et brochure du CFONB : guide client-banque v1.0 et guide « VoP Status Report » v1.0 (09/2025), brochure v1.1 (09/2026) | Guide client-banque en entier ; règles du compte rendu ; brochure |
| R16 | Recommandations pour la comparaison des noms (EPC288-23) | v2.0 (11/2026), en entier |
| R17 | Questions-réponses de la Commission européenne sur ce règlement | Réponses 33, 93, 113, 117 à 120a, 123 et 137 à 140, 148 |

Seul le règlement fait foi : R15 et R16 le disent eux-mêmes, et R17 donne la lecture de la Commission.

La v1.1 du rulebook ne change pas les règles utilisées ici. Son principal changement concret : le BIC échangé entre banques a toujours 11 caractères.

## 3. Ce que le règlement impose

Les paragraphes sont ceux de l'article 5 quater.

| § | Exigence | Précision de la Commission (R17) |
| --- | --- | --- |
| 1 | Vérifier dès que le client a donné les informations du bénéficiaire, et avant qu'il puisse autoriser, quel que soit le canal | À faire pour chaque virement, même vers un bénéficiaire déjà payé (93) |
| 1 a) | Comparer l'IBAN et le nom auprès de la banque du bénéficiaire. Si les noms sont presque équivalents, donner au client le nom associé au compte | |
| 1 b) | Pour une personne morale, un autre identifiant peut servir, si le canal le propose | |
| 1 c) | Compte tenu pour plusieurs bénéficiaires : le client peut ajouter une information | |
| 5 | La vérification n'empêche jamais le client d'autoriser | |
| 6 | Un client non consommateur peut renoncer pour plusieurs ordres groupés, et revenir sur ce choix à tout moment | Jamais pour un virement seul (138), même remis dans un fichier (33). Une microentreprise peut renoncer (139) |
| 7 | Avertir le client du risque et des conséquences sur la responsabilité, y compris s'il renonce | |
| 8 | Si la banque a manqué à ses obligations et que le virement est mal exécuté, elle restitue le montant sans tarder et rétablit le compte | Pas de faute si elle a exécuté ce que le contrat prévoyait (120a) |
| 9 | Zone euro : obligatoire au plus tard le 09/10/2025 | |

L'article 5 ter, paragraphe 2, impose la gratuité du service.

**Virement à date future ou permanent** : la vérification se fait avant l'autorisation, pas à l'échéance (113, 148). Un virement entreposé n'est donc pas vérifié de nouveau.

### Ce que le rulebook ajoute

- Quatre réponses pour un nom : concordance, concordance proche (avec le nom), non-concordance, vérification impossible.
- Cinq secondes au plus entre la demande et la réponse, une seconde de préférence. Sans réponse à temps, la vérification est dite impossible.
- Une demande par bénéficiaire entre banques, même si le client a envoyé un lot.
- Un service ouvert à toute heure, chaque jour de l'année.
- Si la banque tient aussi le compte du bénéficiaire, elle répond elle-même.

## 4. Comment une remise de fichier est vérifiée

Le guide du CFONB (R15) décrit quatre cas pour une entreprise.

| Cas | Déroulement | Ce que la chaîne doit recevoir |
| --- | --- | --- |
| À la volée | Le client dépose un fichier déjà signé. La banque vérifie aussitôt, exécute les virements prévus au contrat et écarte les autres | Tous les virements, avec le résultat de chacun |
| À la demande | Le client fait vérifier un projet, le corrige, le signe, puis le remet | Une remise déjà vérifiée |
| Autorisation en ligne | Le client dépose un fichier non signé, lit les résultats, puis autorise en ligne | Une remise déjà vérifiée |
| Renonciation | Le client signe et remet, sans vérification | Une remise avec renonciation |

**Cas « à la volée ».** La Commission l'admet pour une entreprise (120 et 120a), à deux conditions : le contrat dit quels résultats sont exécutés sans nouvel accord, et la vérification commence dès le dépôt. Le client reçoit quand même le nom exact en cas de concordance proche.

**Virements écartés.** Ils sont comptés comme des rejets, avec le code ISO `BE01`. Si le client veut les exécuter malgré tout, il remet un nouveau fichier qui ne contient qu'eux, sans nouvelle vérification.

**Compte rendu.** La banque rend un « VoP Status Report », au format pain.002.001.10, avec ces statuts :

| Statut | Sens | Niveau |
| --- | --- | --- |
| RCVC | Concordance | Remise, lot, virement |
| RVCM | Au moins un résultat autre que la concordance | Remise, lot |
| RVMC | Concordance proche, avec le nom du titulaire | Virement |
| RVNM | Non-concordance | Virement |
| RVNA | Vérification impossible, avec le motif | Virement |

## 5. Écarts de la chaîne 0.5.2

| Sujet | Situation | Écart |
| --- | --- | --- |
| Autorisation du client | Aucune trace. Une remise déposée est réputée autorisée | La chaîne ne sait pas si la vérification a eu lieu |
| Type de client et contrat | `CPVIRCPT` ne les porte pas | Ni la renonciation ni le cas « à la volée » ne peuvent être contrôlés |
| Rejet BE01 | Absent de nos codes | Le schéma EPC du pain.002 accepte le code, mais pas le libellé `AddtlInf` que recommande le CFONB |
| VoP Status Report | Le schéma EPC du pain.002 n'accepte que le statut `RJCT` | Autre message, à produire par le service, avec le schéma ISO |
| Référence `InstrId` | Jamais lue | Le CFONB recommande de la rendre, pour relier virement et vérification |
| BIC | 8 caractères dans l'annuaire de test | 11 caractères exigés entre banques |
| Nom du bénéficiaire | Toujours présent (RG-11) | Aucun |
| IBAN et BIC déduit | RG-07 et RG-22 | Aucun : la vérification en a besoin aussi |
| Titulaire du compte | Un seul nom de 70 caractères (`CPT-TITULAIRE`) | Pour répondre aux autres banques, il faut tous les titulaires et les noms commerciaux |
| Restitution au client (§ 8) | Aucune écriture de ce type | À traiter avec la tenue de compte |

**Volume.** À cinq secondes par réponse, 20 000 vérifications l'une après l'autre prendraient près de 28 heures. Le service devra les faire en parallèle.

## 6. Solutions comparées

| Solution | Pour | Contre |
| --- | --- | --- |
| A. Service en amont ; la chaîne applique les décisions | Couvre les quatre cas. Le service sert aussi aux virements en ligne et instantanés | Un périmètre de plus |
| B. Vérification dans la chaîne de nuit | Un seul programme à ajouter | Vérification commencée la nuit, alors qu'elle doit suivre le dépôt. Impossible pour un consommateur, qui doit décider avant d'autoriser |
| C. Tous les clients renoncent | Aucun développement | Interdit pour un consommateur et pour un virement seul. Un client peut revenir sur son choix à tout moment |

**Recommandation : solution A.**

```mermaid
flowchart LR
    C["Client"] -->|"remise"| K["Canal de la banque"]
    K -->|"IBAN et nom"| V["Service de vérification"]
    V <-->|"5 secondes au plus"| B["Banque du bénéficiaire"]
    V -->|"compte rendu et avertissement"| C
    C -->|"autorisation ou contrat"| K
    K -->|"remise, résultats et décisions"| N["Chaîne de nuit VIRJ0100"]
```

La chaîne rejette elle-même les virements écartés. Ils passent ainsi par le bouclage (RG-20) et le pain.002 (RG-19) existants, et aucun ne disparaît sans trace.

## 7. Travaux proposés

| Où | Travail | Quand |
| --- | --- | --- |
| Socle de la banque | Type de client, titulaires et noms commerciaux, renonciation datée, contrat « à la volée », preuve d'autorisation | Spécification du socle (phase 0) |
| Nouveau périmètre | Service de vérification, dans les deux rôles : demander et répondre. Comparaison des noms selon R16 | Après le socle |
| VirementSepa | Nouvelle règle, code `BE01`, lecture d'`InstrId` | Avec le nouveau périmètre |
| Tenue de compte | Écriture de restitution | Avec ce périmètre |

La nouvelle règle n'est pas ajoutée à `specs/regles.csv` : sans service en amont, elle rejetterait toutes les remises.

Critères d'acceptation envisagés pour cette règle :

1. Remise vérifiée puis autorisée : exécutée, même si un nom ne concorde pas.
2. Cas « à la volée », résultat prévu au contrat : le virement est exécuté.
3. Cas « à la volée », autre résultat : ce virement seul est rejeté, `BE01`, avant tout débit.
4. Nouvelle remise des virements écartés : exécutée, même si elle n'en contient qu'un, car il a déjà été vérifié.
5. Renonciation d'un non-consommateur, au moins deux virements : exécutée.
6. Renonciation d'un consommateur : refusée.
7. Renonciation pour un fichier d'un seul virement : refusée.
8. Remise sans vérification ni renonciation : refusée avant tout débit.
9. Remise modifiée après la vérification : refusée. La preuve doit donc porter l'empreinte du fichier.
10. Virement entreposé : exécuté à l'échéance sans nouvelle vérification.

## 8. Questions ouvertes

| Question | Suite |
| --- | --- |
| Combien de temps garder la preuve ? Aucune durée n'a été trouvée dans les textes lus. Le rulebook (4.7, point 19) limite l'usage des réponses à l'information du client et aux litiges | Choix du projet, à fixer avec l'archivage (ADR 0011) |
| Quel code ISO rendre pour une remise sans preuve ? `BE01` ne vise que les virements écartés après vérification | R3 et R10 |
| Un client peut-il renoncer pour une seule remise, ou seulement par contrat ? | Choix du projet |
| Quel seuil pour une « concordance proche » ? R16 donne des exemples ; chaque banque choisit et en est responsable | Spécification du service |
| Format des échanges entre banques (API de l'EPC) | À lire avant la spécification du service |
