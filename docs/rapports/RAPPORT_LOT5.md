# Rapport de tests — Lot 5 : adresse complète, remises retenues, purge de l'historique

- Date d'exécution : 23/12/2026
- Environnement : conteneur Docker `bancaire-vir` (Debian bookworm, GnuCOBOL 3.1.2, Python 3.13), sources montées dans le conteneur
- Statut du lot : **terminé**. Aucune règle nouvelle : RG-02, RG-12, RG-14, RG-20 et RG-21 sont complétées. Le référentiel compte 22 règles, toutes livrées.
- Livraison : version [0.5.0](https://github.com/Jn-mond/bancaire-vir/releases/tag/v0.5.0), recettée et promue en production le 23/12/2026 après approbation, image `sha256:7d80806c33f887bdb838021d034f84beb1011fa43d32adaf0ab4d61276d80f46`. L'étiquette `0.5.0` du registre a sa propre empreinte (`sha256:ac333aa4…`) : c'est une liste qui ne désigne que cette image.

## Contenu livré

| PR | Sujet | Décision |
| --- | --- | --- |
| #11 | Codes retour nommés dans les sous-programmes, `BLOCK CONTAINS 0` dans toutes les `FD` | [Normes de codage](../NORMES_CODAGE.md) |
| #12 | Adresse complète du donneur d'ordre et du bénéficiaire, du pain.001 au pacs.008 ; VIRTRN passe de 610 à 2 000 octets ; reprise de l'entrepôt des versions 0.4.x | [ADR 0009](../adr/0009-adresse-complete-et-reprise-de-l-entrepot.md) |
| #13 | Remise retenue dès sa réception, même rejetée en entier à l'entrée (RG-02) | [ADR 0010](../adr/0010-remises-retenues-des-la-reception.md) |
| #14 | Purge de l'historique avec archivage (`VIRPUR`, STEP045), contrôlée par le bouclage ; date de traitement antérieure refusée | [ADR 0011](../adr/0011-purge-et-archivage-de-l-historique.md) |
| #15 | Date de traitement hors du calendrier refusée | [ADR 0011](../adr/0011-purge-et-archivage-de-l-historique.md) |

## Défauts trouvés et corrigés pendant le lot

| Défaut | Conséquence possible | Présent en 0.4.2 |
| --- | --- | --- |
| Premier lot rejeté à l'entrée : l'émetteur retenu pour RG-02 était celui du lot suivant | Remise corrigée et renvoyée non reconnue, second lot payé deux fois si le client changeait ses références | Oui |
| Remise rejetée en entier à l'entrée non retenue | Renvoi sous le même `MsgId` accepté, contrairement à RG-02 | Oui (limite connue) |
| Date de traitement antérieure au dernier passage acceptée | Avec la purge, doublon d'un virement archivé payé | Oui (limite connue) |
| Date hors du calendrier acceptée un jour sans remise | Liste des remises reçues vidée et, avec la purge, historique archivé en entier | Oui, pour la liste des remises |

Chacun a un test qui échoue avec le code d'avant la correction, sauf la date antérieure : son test a été écrit avec la purge et vérifié en désactivant le contrôle.

## Résultats

| Famille | Résultat |
| --- | --- |
| Tests unitaires COBOL | 55 cas réussis sur 55 |
| Tests Python | 285 réussis (111 au lot 4) |
| Scénarios Gherkin | 7 fonctionnalités, 57 scénarios, 217 étapes réussis |
| Contrôle du code Python (ruff) et compilation COBOL stricte | Aucun avertissement |
| Traçabilité | 22 règles au référentiel, 22 livrées, aucune sans test |
| Démonstration `make chaine-demo` | 59 virements émis, 1 rejeté AM04, bouclage juste chaque jour |

## Vérifications marquantes

- **Mise à jour depuis la 0.4.2** : quatre remises de 60 virements ont été entreposées par le vrai code de la 0.4.2, puis terminées par l'ancienne et par la nouvelle version. Comptes, historique et remises reçues sont identiques à l'octet près ; les messages aussi, au numéro de génération près. Sans la reprise, la nouvelle version s'arrête avec le code 12 sans rien changer. Un mois plus tard, l'ancien historique est archivé à l'octet près et les soldes ne bougent pas.
- **Purge** : des passages tirés au hasard sur plusieurs mois montrent que les archives suivies de l'historique redonnent tous les virements imputés, dans l'ordre. La limite des 30 jours est vérifiée au jour près, à cheval sur un 29 février.
- **Pannes introduites exprès** : limite de purge décalée d'un jour dans un sens puis dans l'autre, contrôle de la purge désactivé, date antérieure acceptée. Les tests les détectent toutes.
- **Argent conservé** : `test_conservation.py` rejoue des semaines de traitement au hasard ; le débit de chaque jour égale le total émis, aucun virement n'est payé deux fois.

## Limites et points non vérifiés

- Aucun JCL (`VIRJ0100`, `VIRJ0090`) n'a été exécuté sur z/OS.
- Une date fausse mais présente dans le calendrier est acceptée : la chaîne fait confiance à l'ordonnanceur.
- Les remises retenues par la 0.4.2 gardent leur ancien émetteur pendant 30 jours au plus.
- La destruction des archives au terme légal n'est pas automatisée.
- La date de fin des adresses non structurées n'est pas fixée par l'EPC : `PRM-FIN-ADR-NS` reste à 0.
- Reportés hors du lot : heure limite de réception, circuit interne des virements entre deux comptes de la banque.
- Des tests réussis réduisent le risque, ils ne prouvent pas l'absence de toute erreur.
