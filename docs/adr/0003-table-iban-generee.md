# ADR 0003 — La table des formats IBAN est générée, jamais saisie à la main

- Date : 01/12/2026
- Statut : accepté

## Contexte

Le contrôle IBAN (RG-07, RG-08) a besoin, pour chaque pays, de la longueur de l'IBAN et de la structure du BBAN publiées dans le registre IBAN de SWIFT, autorité d'enregistrement de la norme ISO 13616. Saisir 89 pays à la main serait source d'erreurs.

## Décision

Le copybook `src/copy/VIRIBTB.cpy` est produit par `tools/gen_table_iban.py` à partir des données du registre reprises par le paquet Python schwifty (version figée dans `requirements-dev.txt`). Les territoires qui empruntent le préfixe d'un autre pays (GF, RE, JE…) sont écartés. L'intégration continue régénère la table et échoue si elle diffère du fichier versionné.

## Conséquences

- Une mise à jour du registre se fait en changeant la version de schwifty puis en lançant `make table-iban`.
- Table comparée au registre publié par SWIFT le 23/12/2026 : 89 pays, longueur et structure identiques, position par position. À refaire quand la version de schwifty change.
- Les tests de propriétés comparent le verdict du COBOL à celui de schwifty. L'oracle est indépendant pour l'algorithme (lecture du format, calcul de clé), pas pour les données : la table et l'oracle partagent la même source. D'où la comparaison avec le fichier de SWIFT.
