# ADR 0004 — La remise est validée contre le schéma XSD de l'EPC

- Date : 02/12/2026
- Statut : accepté

## Contexte

Une remise pain.001.001.09 peut être validée contre le schéma ISO 20022 générique ou contre le schéma publié par l'EPC avec ses guides de mise en œuvre (EPC132-08, version 2025 v1.0). Le schéma de l'EPC est plus strict. En l'analysant le 02/12/2026, on constate qu'il impose déjà :

| Règle | Ce que le schéma EPC impose |
| --- | --- |
| RG-04 | `PmtMtd` = TRF, `SvcLvl/Cd` = SEPA, `ChrgBr` = SLEV |
| RG-06 | Montant de 0,01 à 999 999 999,99, deux décimales au plus |
| RG-10 | Format du BIC (motif ISO 9362:2014) |
| RG-11 | Nom du donneur d'ordre et du bénéficiaire obligatoires, 70 caractères au plus |
| RG-13 | `EndToEndId` obligatoire, 35 caractères au plus ; un seul motif non structuré, 140 caractères au plus |

Il n'impose pas : la devise EUR (RG-05), la clé de l'IBAN (RG-07, RG-08), le jeu de caractères latin (RG-12), les adresses (RG-17), ni les règles qui demandent un historique ou le fichier des comptes.

L'EPC précise que ses schémas ne sont pas destinés à la production : ce sont des sous-ensembles de validation technique.

## Décision

L'adaptateur d'entrée valide la remise contre le schéma de l'EPC. Toute non-conformité rejette le fichier entier avec le code FF01 (RG-01), comme le fait une banque qui reçoit un fichier mal formé.

## Conséquences

- RG-04, RG-11 et RG-13 sont entièrement assurées par le schéma : leurs tests sont des remises altérées qui doivent être rejetées en entier.
- RG-06 et RG-10 restent aussi contrôlées en COBOL (VIRMNT, VIRBIC). Ces modules ne rejettent rien de ce qui passe le schéma EPC ; ils servent de seconde barrière si les virements arrivent un jour par un autre canal (fichier CFONB, API) ou si l'on valide contre le schéma ISO générique.
- Les indicateurs TRN-AMT-FLAG et TRN-NOM-FLAG de l'enregistrement VIRTRN ne se déclenchent jamais avec le schéma EPC ; ils sont gardés pour la même raison.
- Le rejet est plus grossier qu'un rejet transaction par transaction : une seule anomalie de format fait rejeter toute la remise. C'est le comportement attendu pour un défaut de format ; les anomalies de fond (clé IBAN, provision, doublons) restent rejetées une par une par le moteur COBOL.
- Option écartée pour l'instant : valider contre le schéma ISO générique et appliquer toutes les règles EPC transaction par transaction. Elle demanderait de télécharger les schémas ISO et d'ajouter au moteur les contrôles aujourd'hui portés par le schéma.
