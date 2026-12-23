# ADR 0009 — Adresse complète et reprise de l'entrepôt

- Date : 23/12/2026
- Statut : accepté ; lève la limite d'adresse notée dans l'ADR 0007

## Contexte

VIRTRN ne gardait que la ville et le pays du donneur d'ordre et du bénéficiaire. La rue, le code postal et les lignes d'adresse du pain.001 étaient perdus, sans que le client le sache. Les schémas de l'EPC (EPC132-08 pour le pain.001, EPC115-06 pour le pacs.008) admettent les mêmes champs d'adresse, avec les mêmes longueurs : rien n'oblige à en perdre un.

## Décisions

1. **Tous les champs admis par l'EPC sont transportés**, et non les seuls rue, code postal et lignes : 14 champs et 2 lignes par partie. Un test compare les zones de VIRTRN aux deux schémas ; il échouera si l'EPC ajoute ou élargit un champ.
2. **VIRTRN passe de 610 à 2 000 octets.** Les 604 premiers octets ne bougent pas. Les nouvelles zones suivent, puis 36 octets de réserve.
3. **Chaque enregistrement porte son format** (`TRN-FORMAT`, positions 605-608, valeur `0002`). La taille du fichier ne suffit pas à reconnaître un ancien fichier : 200 virements de 610 octets font aussi 61 enregistrements de 2 000. La chaîne, STEP070 et VIRCTL refusent un enregistrement sans cette marque (code retour 12).
4. **RG-12 s'applique à chaque zone d'adresse**, puisqu'elle part désormais telle quelle vers la place. Un virement dont la rue contient un caractère hors du jeu latin de l'EPC (`é`, `&`) est rejeté FF01, comme c'était déjà le cas pour la ville. Avant, la rue était perdue et le virement partait.
5. **La reprise de l'entrepôt est un programme séparé** (`virsepa.reprise`), lancé une fois à l'installation. La chaîne ne convertit rien d'elle-même. Il crée une nouvelle génération et laisse l'ancienne intacte. Chaque virement est relu, réécrit et comparé à l'original : au moindre écart, rien n'est écrit.

## Mise en service

1. Terminer la chaîne en cours avec la version 0.4.x, STEP070 compris : la nouvelle version refuse les anciens `VIREMI`.
2. Installer la nouvelle version.
3. Lancer `python -m virsepa.reprise <dossier de l'état>` (sur z/OS, le job de référence `VIRJ0090`). Le relancer est sans effet.
4. Reprendre les chaînes de nuit.

Si l'étape 3 est oubliée, la chaîne rend 12 dès STEP010, ne change rien et nomme le programme à lancer. Pour revenir en arrière avant la première chaîne, réinstaller la 0.4.x et remettre dans `COURANT` le nom de l'ancienne génération.

## Preuve

- `tests/python/test_adresses.py` : chaque zone remplie jusqu'au dernier caractère, émise le jour même ou après l'entrepôt ; adresses tirées au hasard ; caractère interdit dans chaque zone ; anciens entrepôts coupés, décalés ou abîmés.
- Essai fait une fois avec le vrai code 0.4.x : il entrepose 60 virements, puis termine d'un côté la semaine lui-même, de l'autre la nouvelle version la termine après reprise. Sur quatre remises, comptes, historique et remises reçues sont identiques à l'octet, et les messages aussi, au numéro de génération près.

## Limites connues

- Les virements entreposés par une version 0.4.x partent avec la ville et le pays seuls : le reste de leur adresse n'a jamais été gardé.
- `UltmtDbtr`, `UltmtCdtr`, `Purp`, la catégorie de paiement et le motif structuré ne sont toujours pas transportés (ADR 0007).
- Les JCL n'ont pas été exécutés : ils restent des références.
