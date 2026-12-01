# ADR 0001 — Le XML reste aux extrémités, le moteur COBOL lit des enregistrements fixes

- Date : 01/12/2026
- Statut : proposé (à valider avec le dossier de spécifications, lot 0)

## Contexte

La remise du client arrive en ISO 20022 (pain.001.001.09) et les comptes rendus repartent en ISO 20022 (pain.002.001.10, pacs.008.001.08). Les règles métier, elles, sont stables d'une version de message à l'autre.

## Décision

Deux adaptateurs Python encadrent la chaîne : l'un valide le XML contre son schéma et l'aplatit en enregistrements fixes (copybook VIRTRN), l'autre produit les messages de sortie. Les programmes COBOL VIRCTL et VIRIMP ne lisent ni n'écrivent de XML.

## Conséquences

- Un changement de version ISO 20022 ou de format d'entrée ne touche que l'adaptateur.
- Le moteur COBOL se teste avec des fichiers plats, simples à construire et à comparer.
- Sur z/OS, le même découpage se retrouve quand un middleware ou `XML PARSE` alimente un batch existant ; le JCL de référence (lot 3) le montrera.
- Il faut tenir à jour la correspondance XML ↔ VIRTRN : elle est documentée dans le dossier (section 7) et vérifiée par un test d'aller-retour au lot 2.
