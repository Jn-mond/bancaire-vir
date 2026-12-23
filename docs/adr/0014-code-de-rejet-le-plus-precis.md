# ADR 0014 — Le code de rejet le plus précis

- Date : 23/12/2026
- Statut : accepté

## Contexte

La relecture de la liste officielle ISO (édition 3Q2026) a montré deux codes trop vagues :

- **RG-03** rendait AM18 pour un nombre faux et AM10 pour une somme fausse, à la remise comme au lot. La liste réserve AM18 au cas où l'on ignore le niveau de l'erreur. La chaîne le connaît toujours.
- **RG-22** rendait RC01, défini par l'ISO comme un BIC mal formé dans le message. Or le client n'a donné aucun BIC : c'est la banque de l'IBAN qui est inconnue.

Le guide EPC132-08 (§ 2.2.2) admet d'autres codes ISO que les siens quand la banque du donneur d'ordre rejette elle-même. C'est le cas ici. Le guide EPC135-18 v6.1 demande d'éviter un code général quand un motif plus précis existe.

## Décision

| Règle | Erreur | Avant | Maintenant |
| --- | --- | --- | --- |
| RG-03 | Nombre faux dans l'en-tête de la remise | AM18 | AM19 |
| RG-03 | Somme fausse dans l'en-tête de la remise | AM10 | AM16 |
| RG-03 | Nombre faux dans un lot | AM18 | AM20 |
| RG-03 | Somme fausse dans un lot | AM10 | AM17 |
| RG-22 | Banque du bénéficiaire inconnue, sans BIC fourni | RC01 | RC04 |

RC01 reste le code de RG-10, un BIC mal formé. Les rapports de lot et l'ADR 0007 gardent les anciens codes : ils décrivent l'état à leur date.

## Conséquences

- Le client sait où chercher l'erreur. Un logiciel qui lit AM10, AM18 ou RC01 dans nos pain.002 doit reconnaître les nouveaux codes.
- Les rejets, leur niveau, leurs montants et les débits ne changent pas.
- Aucune reprise de données : un rejet déjà rendu garde son code.
- RR02 et RR03 restent employés pour une adresse incomplète (RG-17). La liste ISO conseille des codes plus fins, BE24 et BE25, s'ils sont pris en charge. Le guide EPC135-18 v6.1 prévoit RR02 et RR03 pour une adresse au format non valable.
