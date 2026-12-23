# ADR 0002 — Un COBOL portable vers z/OS, compilé en dialecte IBM strict

- Date : 01/12/2026
- Statut : accepté

## Contexte

Le code est compilé avec GnuCOBOL en intégration continue, avec Visual COBOL sur le poste Windows, et doit rester lisible et transposable pour une équipe Enterprise COBOL sur z/OS.

## Décision

1. Compilation avec `cobc -std=ibm-strict -Wall`. Un avertissement sur un source COBOL fait échouer la construction.
2. Aucune hypothèse sur le jeu de caractères. En EBCDIC, les lettres ne sont pas contiguës : une plage `'A' THRU 'Z'` y inclut des caractères qui ne sont pas des lettres. Les classes de caractères (`SPECIAL-NAMES`, `CLASS`) listent donc les lettres une par une, et la valeur d'une lettre dans le calcul de clé IBAN se lit par sa position dans une chaîne `'ABC…Z'`, jamais par `FUNCTION ORD`.
3. Sous-programmes en `GOBACK`, zones de travail en `LOCAL-STORAGE`, échanges par `LINKAGE` via un copybook dédié.
4. Les programmes de test lisent leurs données dans un fichier séquentiel à longueur fixe, jamais par `ACCEPT` (décision du 23/12/2026, qui remplace la lecture de l'entrée standard : voir plus bas).

## Conséquences

- Le module VIRIBAN compile sans avertissement en dialecte IBM strict (vérifié le 01/12/2026 avec GnuCOBOL 3.1.2).
- La compilation sous Visual COBOL se vérifie sur le poste Windows à chaque lot. Les écarts sont consignés ci-dessous.

## Vérification sous Visual COBOL du 23/12/2026

Première vérification : elle était prévue à chaque lot et n'avait jamais été faite.

**Méthode.** Rocket Visual COBOL 11.0, `DIALECT(ENTCOBOL) BOUND CHECKREFMOD NOOUTDD NOINDD`, compilation en `CHARSET(ASCII)` puis en `CHARSET(EBCDIC)`. Les appels de programmes COBOL faits par les tests du projet, par la démonstration et par 72 passages de la chaîne sur 12 jeux aléatoires ont été enregistrés avec GnuCOBOL : fichiers lus, fichiers écrits, messages, code retour. Ils ont été rejoués avec Visual COBOL, puis comparés octet par octet. En EBCDIC, les fichiers sont convertis avec la page de code 037.

**Résultat après correction**, le même en ASCII et en EBCDIC :

| Programmes | Appels rejoués | Fichiers et codes retour | Messages |
| --- | --- | --- | --- |
| PGVIRCTL, PGVIRIMP, PGVIRPUR, PGVIRBCL | 1 137 | Tous identiques | 25 diffèrent par le statut de fichier affiché (écart 3) |
| SPVIRIBA, SPVIRBIC, SPVIRMNT, SPVIRCAR, SPVIRDAT, par PGVIRPIL | 6 935 demandes distinctes | Tous identiques | Tous identiques |
| Tests unitaires UT | 74 cas | Tous réussis | Tous identiques |

Les 16 programmes compilent sans erreur ni avertissement. Le compilateur signale seulement, pour information, qu'il ignore `BLOCK CONTAINS`.

**Écarts trouvés**

| N° | Écart | Traitement |
| --- | --- | --- |
| 1 | `FUNCTION INTEGER-OF-DATE` sur une date impossible (31 février) : GnuCOBOL rend 0, Visual COBOL arrête le programme (erreur 181, code 32 au lieu de 12). IBM exige une date valide et ne décrit pas l'effet d'une autre | Corrigé : `SPVIRDAT` contrôle la date avant tout calcul. C'est le seul programme qui emploie cette fonction |
| 2 | `ACCEPT` dans une zone de 200 caractères : IBM lit des enregistrements jusqu'à remplir la zone, GnuCOBOL lit une ligne. Le pilote de test `PGVIRPIL` ne trouvait jamais sa marque de fin et bouclait | Corrigé : le pilote lit le fichier du DD `VIRDEM`, dont la fin est contrôlée. `ACCEPT` n'est plus employé |
| 3 | Fichier coupé en plein enregistrement : GnuCOBOL rend le statut `04`, Visual COBOL un statut `9` suivi d'un octet binaire (18), illisible dans le message | Accepté : le code retour est 12 et le message nomme le fichier dans les deux cas. Visual COBOL sert à vérifier, pas à exploiter |

L'écart 1 ne pouvait pas valider un traitement faux : la chaîne traite tout code retour inconnu comme 12 (ADR 0008).

**Non vérifié sous Visual COBOL** : les pannes d'écriture (disque plein), simulées par un mécanisme propre à Linux, et l'enchaînement Python (`virsepa.chaine`), qui ne tourne pas sous Windows. Cette vérification ne remplace pas un essai avec Enterprise COBOL sur z/OS.
