# ADR 0013 — Noms des composants : type, application, objet

- Date : 23/12/2026
- Statut : accepté

## Contexte

Tous les composants commençaient par `VIR`. Rien ne distinguait `VIRPUR`, un programme, de `VIRCPT`, une copie. `VIRCPT` désignait même à la fois la copie et le fichier des comptes. Le suffixe `L` des copies d'interface et le suffixe `UT` des tests obligeaient à abréger le nom : `VIRCRUT` testait `VIRCAR`.

IBM limite un nom de membre à 8 caractères et déconseille certains préfixes, mais ne définit pas de convention par type. Le choix revient au site.

## Décision

Un nom a 8 caractères : type (2), application (3), objet (3).

| Type | Composant | Lancé par |
| --- | --- | --- |
| `PG` | Programme principal | Un JCL, ou une transaction CICS |
| `SP` | Sous-programme | Un `CALL`, jamais un JCL |
| `CP` | Copie | Un `COPY` |
| `UT` | Test unitaire | La construction |
| `PS` | Procédure stockée Db2 (réservé) | Un `CALL` SQL |

1. La copie d'interface et le test d'un sous-programme portent les mêmes 6 caractères que lui : `SPVIRBIC`, `CPVIRBIC`, `UTVIRBIC`.
2. La copie d'un enregistrement ou d'une table, partagée par plusieurs programmes, porte le nom de la donnée : `CPVIRTRN`. La rattacher à un seul programme serait trompeur, la dupliquer ferait diverger les définitions.
3. Les 6 caractères sont uniques entre `PG` et `SP`. Sinon, on ne saurait plus à qui appartient la copie.
4. `SP` ne désigne jamais une procédure stockée, souvent abrégée ainsi dans le monde Db2.
5. Les fichiers, les DD, les jobs et les zones ne changent pas. `VIRCPT` ne désigne plus que le fichier.

## Correspondance

Les ADR 0001 à 0012, les rapports de lot et le journal des versions passées gardent les anciens noms : ils décrivent leur époque.

| Ancien nom | Nouveau nom | Rôle |
| --- | --- | --- |
| VIRADPIN | PGVIRADE | Adaptateur d'entrée (Python) |
| VIRCTL | PGVIRCTL | Contrôle |
| VIRIMP | PGVIRIMP | Imputation |
| VIRPUR | PGVIRPUR | Purge |
| VIRBCL | PGVIRBCL | Bouclage |
| VIRADPAC | PGVIRADS | Adaptateur de sortie (Python) |
| VIRIBAN, VIRIBANL, VIRIBUT | SPVIRIBA, CPVIRIBA, UTVIRIBA | IBAN |
| VIRBIC, VIRBICL, VIRBCUT | SPVIRBIC, CPVIRBIC, UTVIRBIC | BIC |
| VIRMNT, VIRMNTL, VIRMNUT | SPVIRMNT, CPVIRMNT, UTVIRMNT | Montant |
| VIRCAR, VIRCARL, VIRCRUT | SPVIRCAR, CPVIRCAR, UTVIRCAR | Jeu de caractères |
| VIRIBTB | CPVIRIBT | Table des formats IBAN |
| VIRTRN, VIRREJ, VIRCPT, VIRHIS, VIRMSG, VIRRCU, VIRCAL, VIRPRM (copies) | `CP` + le même nom | Enregistrements |
| VIRPILOT, VIRLECTD | PGVIRPIL, PGVIRLEC | Pilotes de test |

## Conséquences

- Le JCL et la bibliothèque de chargement s'installent ensemble : un ancien JCL ne trouverait pas les nouveaux programmes.
- Les messages de la chaîne commencent par les nouveaux noms. Une surveillance qui cherche `VIRBCL;BOUCLAGE;KO` doit chercher `PGVIRBCL;BOUCLAGE;KO`.
- Il reste 3 caractères pour l'objet. Chaque application tient la liste de ses abréviations dans son dossier de spécifications.
- `tests/python/test_noms_composants.py` contrôle ces règles.
