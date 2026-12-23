# ADR 0008 — Aucun incident silencieux

- Date : 23/12/2026
- Statut : accepté

## Contexte

Une relecture complète de la version 0.4.0 a montré que la chaîne pouvait rendre un code retour 0 ou 4 alors que le résultat était faux. Chaque défaut a été reproduit par un test avant d'être corrigé (`tests/python/test_zero_erreur.py`). Les plus graves :

| Défaut de la version 0.4.0 | Effet |
| --- | --- |
| Un commentaire XML coupait une valeur : `1<!-- x -->00.00` était lu `1` | Débit de 1 euro au lieu de 100 |
| Un doublon d'un virement encore entreposé n'était pas vu (RG-14 ne lisait que l'historique) | Virement payé deux fois |
| Un programme COBOL planté (code 1, ou négatif pour un signal) passait pour « 4 ou moins » | Génération validée sans bouclage |
| Disque plein : aucun `WRITE` ni `CLOSE` n'était contrôlé | Comptes, historique ou virements perdus, code retour 0 |
| Un fichier coupé était lu comme un fichier terminé | Compte disparu, doublon non détecté |
| Échéance passée d'un jour (traitement manqué) : STEP070 refusait le virement après le débit | Compte débité, virement jamais parti |
| Un identifiant client hors du jeu Latin-1 arrêtait STEP070 | Aucun virement du jour ne partait, comptes débités |

## Décisions

1. **Un code retour hors de 0, 4, 12, 16 vaut 12.** L'orchestrateur ne fait confiance qu'aux codes que les programmes rendent volontairement. Toute panne (fichier absent, taille fausse, écriture impossible) rend 12 sur l'étape en cours.
2. **Une lecture finit au statut `10`, une écriture vaut le statut `00`.** Tout autre statut rend 12, dans les trois programmes de la chaîne. Les dates, montants, soldes et statuts lus dans les fichiers permanents sont contrôlés avant emploi.
3. **Le bouclage (RG-20) couvre aussi les comptes et l'historique.** VIRBCL lit en plus `VIRCPT(0)`, `VIRCPTN` et `VIRHISJ` : aucun compte perdu ni ajouté, baisse totale des soldes égale au total émis, historique égal aux virements émis, au centime.
4. **RG-14 couvre l'entrepôt.** VIRCTL lit VIRTRN deux fois : d'abord pour retenir les virements sortis de l'entrepôt, puis pour contrôler. Cela complète l'ADR 0006, qui limitait la recherche entre les jours à l'historique.
5. **Un virement débité part toujours.** Un entreposé réglé après son échéance est émis à la date du jour, avec une alerte `RETARD` et le code retour 4. Cela remplace le refus décrit dans l'ADR 0007, décision 4.
6. **Identifiants des messages.** Le numéro de génération entre dans les `MsgId` et `TxId` (`TRNV-SCT-20261202-0002`) et dans les noms de fichier : deux passages le même jour ne produisent plus deux messages de même identifiant. Une relance de STEP070 sur la même génération redonne les mêmes octets.
7. **STEP070 écrit tous les messages ou aucun**, et retire les messages périmés d'un passage précédent de la même génération.
8. **Le XML d'entrée est lu sans commentaire ni instruction de traitement.** Un fichier avec une DTD est rejeté (FF01, RG-01).
9. **Une seule chaîne à la fois** sur un même état, par un verrou du système. Une génération restée d'une coupure avant la bascule est remplacée. Les fichiers sont forcés sur le disque avant la bascule, et un fichier des comptes vide est refusé.
10. **Compilation avec `-debug`** : débordements d'indice et zones non numériques arrêtent le programme au lieu de donner un résultat faux.

11. **Un client ne voit jamais les références d'un autre.** Deux clients peuvent employer le même `MsgId`. VIRREJ passe de 150 à 190 octets et porte l'origine du virement et le compte débité : les rejets sortis de l'entrepôt donnent un pain.002 par compte. STEP070 refuse un VIRREJ sans origine, donc un fichier de la version précédente.

## Mise en service

VIRREJ change de longueur. Il ne sert qu'à STEP070 de la même génération : terminer la chaîne en cours avec la version 0.4.0 avant d'installer la nouvelle. Les fichiers permanents (comptes, historique, entrepôt) gardent leur format.

## Preuve

`tests/python/test_conservation.py` tire au hasard des semaines de traitement (remises renvoyées, doublons, jours manqués, coupures) et tient ses propres comptes à partir des seuls messages émis : le débit de chaque jour égale le total envoyé à la place, aucun virement n'est payé deux fois, tout virement reçu est payé, rejeté ou en attente.

## Limites connues

- Une remise qui débite plusieurs comptes d'un même client donne, pour ses virements entreposés, un pain.002 par compte et non un seul : la banque n'a pas encore de référentiel client pour les réunir.
- Un virement entreposé rejeté le jour même où le client en renvoie un identique bloque aussi le second (AM05, RG-14) : le client peut le renvoyer le lendemain. Le choix évite tout double paiement.
- La chaîne n'interdit pas de passer une date antérieure au dernier passage. Limite levée par l'ADR 0011.
- Une remise rejetée en entier avant VIRCTL n'enregistre pas son `MsgId` (ADR 0007, décision 5). Limite levée par l'ADR 0010, sauf pour un fichier hors schéma.
- Aucune erreur matérielle de lecture n'a été simulée ; les tests coupent les fichiers et limitent la taille d'écriture.
- Rien n'a été exécuté sur z/OS : le JCL reste une référence.
- Des tests réussis réduisent le risque, ils ne prouvent pas l'absence de toute erreur.
