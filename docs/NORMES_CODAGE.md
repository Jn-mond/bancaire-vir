# Normes de codage COBOL et JCL

Cette norme s'applique à tout nouveau code COBOL et JCL, et à tout programme existant quand on le modifie. Elle complète l'[ADR 0002](adr/0002-cobol-portable-ibm.md) (COBOL portable vers z/OS) et le [processus de livraison](CONTRIBUER.md).

Chaque règle porte son origine :

- **IBM** : exigence ou recommandation d'une documentation IBM citée en section 7 ;
- **Projet** : convention choisie ici. Elle n'est pas imposée par IBM, et une autre équipe peut en avoir une différente.

## 1. Noms

| Élément | Règle | Exemple | Origine |
| --- | --- | --- | --- |
| Programme, copybook | 8 caractères : type (2) + application (3) + objet (3), lettres et chiffres seulement ([ADR 0013](adr/0013-noms-des-composants.md)). Le `PROGRAM-ID` est égal au nom du fichier | `PGVIRCTL` | IBM (longueur d'un membre), Projet (le reste) |
| Type | `PG` programme principal, lancé par un JCL ou une transaction. `SP` sous-programme, lancé par un `CALL`. `CP` copie. `UT` test unitaire. `PS` réservé aux procédures stockées Db2 | `PGVIRIMP`, `SPVIRBIC` | Projet |
| Application | 3 lettres propres au domaine, `VIR` pour les virements | `PGVIRIMP` | Projet |
| Objet | 3 caractères, uniques dans l'application entre `PG` et `SP` | `PGVIRIMP` | Projet |
| Préfixes interdits aux programmes | `AFB AFH CBC CEE CEH CEL CEQ CEU DFH DSN EDC FOR IBM IFY IGY`, et `IGZ` par prudence : un `CALL` pourrait atteindre une routine IBM | | IBM (`IGZ` : Projet) |
| Copybook d'interface, test unitaire | Les 6 mêmes caractères que le sous-programme | `SPVIRBIC` → `CPVIRBIC`, `UTVIRBIC` | Projet |
| Copybook d'enregistrement ou de table | `CP` + nom de la donnée, sans lien avec un seul programme | `CPVIRTRN` | Projet |
| Fichier (data set) | Qualifiants de 1 à 8 caractères, 44 caractères au total, sans accent | `RECE.VIR.VIRTRN` | IBM |
| DD | Nom du fichier logique, suffixe d'une lettre pour distinguer les étapes | `VIRREJC`, `VIRREJI` | Projet |
| Job, étape | `VIRJnnnn`, `STEPnnn` de 10 en 10 | `VIRJ0100`, `STEP030` | Projet |
| Paragraphe | Numéro à 4 chiffres + verbe à l'infinitif | `3000-IMPUTER-UN-VIREMENT` | Projet |

### Préfixes de données

| Préfixe | Emplacement |
| --- | --- |
| `W-` | `WORKING-STORAGE` |
| `L-` | `LOCAL-STORAGE` |
| Préfixe du copybook (`VBC-`, `TRN-`…) | Zones d'interface et d'enregistrement |
| `F-` / `FS-` | Fichier et son `FILE STATUS` |
| `IX-` | Index de table |

`LS-` est interdit dans le nouveau code : beaucoup d'équipes le lisent « Linkage Section », alors qu'il désigne ici la `LOCAL-STORAGE`.

## 2. Maintenabilité (Projet)

1. **Pas de valeur magique.** Un code retour, un statut ou une liste de valeurs admises se déclare en niveau 88 et se pose par `SET … TO TRUE`. Le copybook d'interface reste la seule définition des codes retour.
2. **Pas de condition abrégée négative** (`NOT = 8 AND NOT = 11`). On écrit un niveau 88 : `IF NOT L-LONGUEUR-VALIDE`.
3. Un paragraphe a une seule responsabilité. Pas de `GO TO`, `ALTER`, `NEXT SENTENCE` ni `PERFORM … THRU`. Chaque instruction conditionnelle est fermée par son `END-…`.
4. Une règle de gestion vit dans un seul programme, avec son numéro `RG-nn` en commentaire et ses sources dans l'en-tête.
5. Un sous-programme n'a qu'un paramètre, décrit par son copybook d'interface.
6. Les tailles de table sont déclarées une fois, et le dépassement est contrôlé.

## 3. Robustesse

1. **Tout fichier a un `FILE STATUS`, et ce statut est contrôlé après chaque `OPEN`, `READ`, `WRITE` et `CLOSE`.** (Projet)
2. **Une fin de fichier est le statut `10`, et lui seul.** Une boucle qui s'arrête sur « différent de `00` » est suivie d'un contrôle : tout autre statut que `10` donne le code retour 12. (Projet)
3. Une zone numérique reçue de l'extérieur est testée `IS NUMERIC` avant tout calcul. (Projet)
4. Un calcul de montant dont le résultat peut dépasser la zone porte `ON SIZE ERROR`. Aucun montant en virgule flottante. (Projet)
5. Un `EVALUATE` sur des valeurs externes a toujours un `WHEN OTHER` qui signale l'anomalie. (Projet)
6. Codes retour des programmes : 0 normal, 4 rejets présents, 12 erreur technique, 16 bouclage faux. (Projet)
7. Fichiers séquentiels à enregistrements fixes : `BLOCK CONTAINS 0 RECORDS` dans la `FD`. Sans cette clause ni l'option `BLOCK0`, le fichier est considéré comme non bloqué. (IBM)

## 4. Portabilité z/OS et options de compilation

| Contexte | Options | Origine |
| --- | --- | --- |
| CI du projet (GnuCOBOL) | `-std=ibm-strict -Wall -debug`, tout avertissement bloque, contrôles à l'exécution actifs | Projet |
| Recette sur z/OS (Enterprise COBOL 6) | `SSRANGE` (débordements), `NUMCHECK` (données numériques invalides), `INITCHECK` (zones non initialisées) | Options IBM, choix Projet |
| Production sur z/OS | `OPT(2)`, `ARCH` et `TUNE` au niveau de la machine, `NOSSRANGE`, `NONUMCHECK` | IBM (guide de performance) |

- Aucune hypothèse sur le jeu de caractères : pas de plage `'A' THRU 'Z'`, dont les lettres ne se suivent pas en EBCDIC (ADR 0002).
- `FUNCTION INTEGER-OF-DATE` seulement dans `SPVIRDAT`, qui contrôle la date avant : sur une date impossible, l'effet dépend du compilateur (ADR 0002). `test_zero_erreur.py` le contrôle.
- Pas de `ACCEPT` pour lire des données : sur z/OS, il enchaîne les enregistrements jusqu'à remplir la zone. Lire un fichier, dont la fin se contrôle (règle 3.2).
- N'employer une nouveauté d'Enterprise COBOL que si GnuCOBOL la compile, ou l'isoler et le consigner dans un ADR : sinon elle échappe à la CI.

Les options z/OS sont une cible : le projet n'a encore été compilé sur aucun z/OS. Il a été compilé et comparé avec Visual COBOL le 23/12/2026 (ADR 0002).

## 5. Modernisation

1. La règle de gestion est dans un sous-programme sans fichier ni écran, appelable par le batch aujourd'hui et par une API ou une transaction demain.
2. Les formats d'échange (XML ISO 20022) restent aux extrémités de la chaîne (ADR 0001).
3. Code, JCL, copybooks et tests sont dans Git, avec revue, tests automatiques à chaque PR et promotion d'un artefact construit une seule fois. IBM recommande aussi un gestionnaire de sources fondé sur Git et des tests automatisés dans le pipeline.
4. Correspondance sur z/OS : construction par IBM Dependency Based Build, tests unitaires par IBM Test Accelerator for Z. Non utilisés ici.
5. Tout nouveau JCL emploie `IF/THEN/ELSE/ENDIF` plutôt que `COND`, dont la logique est inversée. (Projet)

## 6. État du code existant

Relevé du 23/12/2026, par lecture du code de la version 0.4.0. Les écarts de priorité 1 (erreur de lecture prise pour une fin de fichier, statut non contrôlé après `WRITE` et `CLOSE`) sont corrigés dans `PGVIRCTL`, `PGVIRIMP` et `PGVIRBCL` : voir l'[ADR 0008](adr/0008-aucun-incident-silencieux.md).

**Conforme** : longueur, première lettre et préfixe de tous les noms de programmes, copybooks, étapes et DD ; `PROGRAM-ID` égal au nom du fichier ; aucun `GO TO`, `ALTER`, `NEXT SENTENCE` ni `PERFORM … THRU` ; `FILE STATUS` déclaré pour chaque fichier et contrôlé à l'ouverture.

**Corrigé après la version 0.4.2**, sans changement de résultat : `BLOCK CONTAINS 0` dans toutes les `FD` (règle 3.7), codes retour posés par leur niveau 88 (règle 2.1) dans `SPVIRBIC`, `SPVIRCAR`, `SPVIRIBA` et `SPVIRMNT`, préfixe `L-` au lieu de `LS-`. `test_zero_erreur.py` contrôle ces trois points.

| Priorité | Écart | Où | Risque |
| --- | --- | --- | --- |
| 3 | Code retour du programme (`W-RC`) écrit en dur (règle 2.1) | `PGVIRCTL`, `PGVIRIMP` | Lisibilité |

**Renommé après la version 0.5.1** : tous les programmes et copybooks, selon l'[ADR 0013](adr/0013-noms-des-composants.md). `test_noms_composants.py` contrôle les noms.

Noms proches à ne pas confondre : `CPVIRCAL` est la copie du calendrier, `CPVIRCAR` l'interface du contrôle des caractères. Une confusion ne passe pas la compilation : leurs zones ont des préfixes différents.

## 7. Sources

- IBM, *Enterprise COBOL for z/OS 6.5 Programming Guide* : préfixes à éviter. <https://www.ibm.com/docs/en/SS6SG3_6.5/pdf/pgmvs.pdf>
- IBM, *Enterprise COBOL for z/OS 6.5 Customization Guide* : option `BLOCK0`. <https://www.ibm.com/docs/en/SS6SG3_6.5/pdf/cg.pdf>
- IBM, *Enterprise COBOL for z/OS 6.5 Performance Tuning Guide* : options de production. <https://www.ibm.com/docs/en/SS6SG3_6.5/pdf/perfguide.pdf>
- IBM, *Enterprise COBOL for z/OS 6.5 Migration Guide* : `NUMCHECK`, `INITCHECK`. <https://www.ibm.com/docs/en/SS6SG3_6.5/pdf/mg.pdf>
- IBM, *Enterprise COBOL for z/OS 6.4 Language Reference* : `INTEGER-OF-DATE` et `ACCEPT`. <https://www.ibm.com/docs/en/cobol-zos/6.4.0?topic=functions-integer-date>, <https://www.ibm.com/docs/en/cobol-zos/6.4.0?topic=statement-data-transfer>
- IBM, *z/OS data set naming rules*. <https://www.ibm.com/docs/en/engineering-lifecycle-management-suite/workflow-management/7.1.0?topic=definitions-zos-data-set-naming-rules>
- IBM, *IBM Z DevOps Guide*. <https://ibm.github.io/z-devops-acceleration-program/pdf/z-devops-guide.pdf>

Consultées par recherche documentaire le 23/12/2026, sans relecture intégrale des guides.
