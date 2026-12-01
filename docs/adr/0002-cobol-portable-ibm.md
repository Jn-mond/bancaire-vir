# ADR 0002 — Un COBOL portable vers z/OS, compilé en dialecte IBM strict

- Date : 01/12/2026
- Statut : accepté

## Contexte

Le code est compilé avec GnuCOBOL en intégration continue, avec Visual COBOL sur le poste Windows, et doit rester lisible et transposable pour une équipe Enterprise COBOL sur z/OS.

## Décision

1. Compilation avec `cobc -std=ibm-strict -Wall`. Un avertissement sur un source COBOL fait échouer la construction.
2. Aucune hypothèse sur le jeu de caractères. En EBCDIC, les lettres ne sont pas contiguës : une plage `'A' THRU 'Z'` y inclut des caractères qui ne sont pas des lettres. Les classes de caractères (`SPECIAL-NAMES`, `CLASS`) listent donc les lettres une par une, et la valeur d'une lettre dans le calcul de clé IBAN se lit par sa position dans une chaîne `'ABC…Z'`, jamais par `FUNCTION ORD`.
3. Sous-programmes en `GOBACK`, zones de travail en `LOCAL-STORAGE`, échanges par `LINKAGE` via un copybook dédié.
4. Les programmes de test lisent l'entrée standard (`ACCEPT`), équivalent du `SYSIN` d'un JCL.

## Conséquences

- Le module VIRIBAN compile sans avertissement en dialecte IBM strict (vérifié le 01/12/2026 avec GnuCOBOL 3.1.2).
- La compilation sous Visual COBOL reste à vérifier sur le poste de Breda à chaque lot ; tout écart sera consigné ici.
