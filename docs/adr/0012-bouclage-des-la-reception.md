# ADR 0012 — Bouclage dès la réception, ordre de passage et références du client (RG-15, RG-19, RG-20)

- Date : 23/12/2026
- Statut : accepté ; complète les ADR 0005 (ordre de STEP020), 0007 (RG-19, RG-22 hors bouclage) et 0010 (`VIRRCU`)

## Contexte

Le dossier de spécifications du lot 0, absent du poste pendant les lots 4 et 5, a été retrouvé et comparé à la version 0.5.0. Des essais ont montré quatre écarts :

1. **RG-20** demande « reçus = acceptés + rejetés + en attente ». Le bouclage partait de `VIRTRN`, donc après l'adaptateur d'entrée. Un virement perdu ou un montant changé à la lecture du fichier donnait un code retour 0. La relecture de l'entrepôt n'était pas contrôlée non plus. Aucun défaut de ce genre n'est connu : c'est le contrôle qui manquait.
2. **RG-15** demande des débits « dans l'ordre du fichier », sans dire qui passe d'abord entre la remise du jour et l'entrepôt. La remise du jour passait devant des virements acceptés plus tôt, et pouvait donc prendre leur provision.
3. **RG-19** demande des références « reprises à l'identique ». Les espaces de début et de fin étaient perdus.
4. Quand deux lots d'une remise portaient le même `PmtInfId`, le rejet d'un lot entier cachait dans le pain.002 les rejets de son homonyme. Le client n'en était pas informé.

## Décisions

1. **L'adaptateur transmet le nombre et le total reçus** dans `VIRRCU`, qui passe de 80 à 100 octets. Ce sont les totaux que RG-03 a comparés à ceux que le client déclare. VIRBCL vérifie, en nombre et en montant :
   - reçus + entrepôt relu = entrés dans la chaîne + écartés par l'adaptateur (`VIRREJA`) ;
   - entrepôt relu = entrepôt de la veille (`VIRATT(0)`, DD `VIRATTV`).

   Un écart rend 16 et rien n'est validé. Un fichier illisible (RG-01) n'a pas de total sûr : rien n'est reçu, rien ne doit entrer.
2. **Les virements entreposés passent avant la remise du jour**, les plus anciens d'abord. STEP020 et les concaténations `VIRTRN` du JCL suivent cet ordre.
3. **Les espaces de bord d'une référence sont comptés à part**, dans des zones `-BORDS` de `VIRTRN`, `VIRREJ` et `VIRRCU` (deux chiffres pour le début, deux pour la fin, blanc s'il n'y en a pas). `MsgId`, `PmtInfId` et `EndToEndId` repartent ainsi à l'identique. La référence elle-même reste sans ses bords : RG-02 et RG-14 comparent comme avant, et un espace ajouté ne cache pas un doublon.
4. **Un caractère hors du jeu de l'EPC reste rendu « ? »**, à sa place, dans le pain.002 du rejet FF01. Le guide EPC132-08 impose le même jeu de caractères au pain.002 : le recopier rendrait notre message non conforme. L'espace insécable en bord de référence, jusqu'ici effacé, est maintenant rejeté comme les autres.
5. **Une tabulation ou un retour à la ligne autour d'une référence est retiré** avec les espaces voisins : c'est la mise en page du XML.
6. **Un lot rejeté en entier a toujours son propre bloc** dans le pain.002.

## Conséquences

- `VIRTRN` garde ses 2 000 octets et sa marque `0002` : les nouvelles zones sont prises sur la réserve. Aucune reprise n'est nécessaire. Un virement entreposé par la 0.5.0 a ces zones à blanc et repart comme avant.
- `VIRREJ` passe de 190 à 200 octets. La chaîne en cours doit être terminée, STEP070 compris, avant d'installer la nouvelle version.
- Le bouclage compare des nombres et des totaux. Deux erreurs qui se compensent exactement dans la même remise (un euro de plus ici, un de moins là) ne seraient pas vues.
- Les espaces de bord du motif de paiement (`RmtInf/Ustrd`), des noms et des adresses restent retirés : RG-19 ne vise que les références.

## Preuve

`tests/python/test_reception.py`, écrit avant la correction : 24 de ses 30 premiers cas échouaient avec la version 0.5.0. Il provoque les pannes de l'adaptateur et de la relecture de l'entrepôt.
