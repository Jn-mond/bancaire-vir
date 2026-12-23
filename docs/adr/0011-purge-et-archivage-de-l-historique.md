# ADR 0011 — Purge et archivage de l'historique

- Date : 23/12/2026
- Statut : accepté ; réalise la purge annoncée par l'ADR 0005, lève une limite de l'ADR 0008 (date de traitement antérieure)

## Contexte

L'historique des virements imputés (`VIRHIS`) ne sert à la chaîne que pour la recherche des doublons, sur 30 jours (RG-14, `PRM-DUREE-DOUBLON`). Il grandissait pourtant sans fin et était recopié en entier à chaque génération.

Le supprimer n'est pas permis : le Code de commerce impose dix ans de conservation pour les documents comptables et leurs pièces justificatives (article L123-22), le Code monétaire et financier cinq ans pour les documents relatifs aux opérations des clients (article L561-12).

## Décisions

1. **Purger, c'est archiver.** Un nouveau programme, `VIRPUR` (STEP045), sépare l'historique en deux fichiers, sans rien supprimer :
   - `VIRHIS`, nouvelle génération : les virements dont l'âge ne dépasse pas `PRM-DUREE-DOUBLON`. C'est la condition même de VIRCTL ; un virement archivé ne peut donc plus manquer à la recherche ;
   - `VIRHISA` : les virements sortis ce jour, rangés dans la génération du jour. Les `VIRHISA` de toutes les générations, suivis du dernier `VIRHIS`, redonnent l'historique complet.
2. **Le bouclage (RG-20) contrôle la purge.** VIRBCL relit l'historique de la veille et celui du jour. Il doit retrouver chaque virement, à l'octet près et dans l'ordre, soit dans le fichier gardé, soit dans l'archive, et rien de plus. Sinon, code retour 16 et rien n'est validé.
3. **La date de traitement ne recule plus.** Après une purge, un passage daté d'avant ne verrait plus certains virements, et leur double serait payé. La génération garde donc la date de son traitement dans `VIRPRM`, et la chaîne refuse une date antérieure (code retour 12). Un second passage le même jour reste permis. `VIRPUR` refuse aussi un historique postérieur à la date du jour : c'est la seule protection sur z/OS, où l'ordonnanceur met `VIRPRM` à jour.
4. **La date de traitement doit être dans le calendrier.** VIRCTL la refuse sinon (code retour 12), même sans virement ce jour-là. Une année mal saisie archiverait tout l'historique, puis ferait refuser les vraies dates.

## Conséquences

- Le format de `VIRHIS` ne change pas : aucune reprise. Le premier passage après l'installation archive d'un coup tout ce qui a plus de 30 jours.
- **Ne pas supprimer les anciennes générations** sans avoir mis leurs `VIRHISA` à l'abri. Le projet n'en supprime aucune et n'automatise pas la destruction au terme légal.
- **Augmenter `PRM-DUREE-DOUBLON`** demande de remettre d'abord dans `VIRHIS` les virements archivés de la nouvelle période. Sans cela, la recherche ne couvre la nouvelle durée que peu à peu.
- Les générations créées avant cette version ne portent pas de date de traitement : la date n'est contrôlée par la chaîne qu'à partir du deuxième passage.
- **Limite** : une date fausse mais présente dans le calendrier (un mois d'avance, par exemple) reste acceptée. La chaîne fait confiance à la date fournie par l'ordonnanceur.
- Sur z/OS, une base GDG est limitée en nombre de générations : le JCL de référence demande `NOSCRATCH` et une classe de gestion SMS pour l'archive. Il n'a pas été exécuté.

Option écartée : un tri DFSORT avec `OUTFIL INCLUDE`. Il ferait la séparation, mais la règle des 30 jours serait alors écrite deux fois, dans deux langages.

## Preuve

`tests/python/test_purge.py` : limite exacte (30ᵉ et 31ᵉ jour, à cheval sur un 29 février), passages tirés au hasard sur plusieurs mois, coupure avant la validation, date dans le passé. `tests/python/test_zero_erreur.py` : virement perdu, ajouté ou modifié d'un octet par la purge, disque plein, fichier coupé.
