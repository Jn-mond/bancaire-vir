# Processus de développement et de livraison

Ce document fixe la façon dont une modification arrive dans `main`, puis dans les environnements de recette et de production. Il s'applique à tous : au responsable du projet, aux contributeurs et aux assistants de développement.

Le modèle retenu est le *trunk-based development* avec promotion d'artefact :

```
feature/…  ──PR + CI──▶  main  ──étiquette vX.Y.Z──▶  image construite une fois
                                                          │
                                          recette  ◀──────┤  même image (empreinte)
                                                          │
                              production (approbation) ◀──┘  même image, promue
```

## 1. Principes

- `main` est la seule branche permanente. Elle est toujours livrable : chaque commit y passe toute la vérification.
- Rien n'arrive dans `main` sans une pull request (PR) dont la CI est verte et qui a été relue.
- Les branches de travail sont courtes : quelques jours au plus. Un lot important se découpe en plusieurs PR.
- **Un environnement n'est pas une branche.** On construit une seule fois, à partir d'une étiquette de version, et on promeut le même artefact de la recette vers la production. Ce qui part en production a donc passé la recette, octet pour octet.
- Pour toute règle de gestion nouvelle ou modifiée, on écrit d'abord ses tests, puis le code (voir [la méthode du README](../README.md#méthode)). Chaque test cite sa règle ; un test Python sans règle donne sa raison avec `@pytest.mark.technique("raison")`.
- Tout nouveau code COBOL ou JCL, et tout programme modifié, respecte les [normes de codage](NORMES_CODAGE.md).
- Toute décision d'architecture ou d'interprétation d'une règle fait l'objet d'un ADR (`docs/adr/`).

## 2. Branches

| Branche | Usage |
| --- | --- |
| `main` | Seule branche permanente, protégée. Pas de commit direct, pas de force-push |
| `feature/<sujet>` | Un lot ou un incrément de lot, par exemple `feature/lot4-sorties-iso20022` |
| `fix/<sujet>` | Correction d'une anomalie |
| `chore/<sujet>`, `ci/<sujet>`, `docs/<sujet>` | Outillage, intégration continue, documentation |
| `release/X.Y` | Seulement pour corriger une version déjà livrée pendant que `main` a avancé (voir section 6) |

Pas de branche `develop` ni de branche par environnement. Elles créent des écarts permanents à resynchroniser, d'où des correctifs perdus et des écarts entre ce qui a été recetté et ce qui est livré.

Une branche part de `main` à jour et ne vit que le temps de sa PR. Avant la fusion, on la remet à jour sur `main` par un rebase et on relance la vérification.

## 3. Commits et titres de PR

- Format [Conventional Commits](https://www.conventionalcommits.org/fr/v1.0.0/) : type anglais normalisé, portée facultative, description en français.
  - Exemples : `feat(lot4): sorties pain.002 et pacs.008`, `fix(iban): clé MOD 97 des IBAN à lettres`, `ci: image Docker vérifiée dans la CI`.
  - Types : `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`, `chore`, `revert`. Un `!` après le type signale une rupture de compatibilité (format d'enregistrement, interface).
- Première ligne de 72 caractères au plus, puis une ligne vide et le détail si besoin.
- La fusion se fait par « Squash and merge » : le **titre de la PR** devient le message du commit dans `main`. La CI contrôle donc ce titre (job `titre-pr`). Les commits intermédiaires de la branche sont libres, mais chacun compile.
- Aucun secret, aucune donnée réelle : les jeux de données sont synthétiques (voir le README).
- Un commit écrit avec un assistant le mentionne par une ligne `Co-Authored-By:`.

## 4. Vérification locale avant d'envoyer

Dans l'image Docker du projet, environnement de référence :

```
docker build -t bancaire-vir .
docker run --rm -v "$PWD:/app" bancaire-vir make clean ci
docker run --rm -v "$PWD:/app" bancaire-vir make chaine-demo
```

`make ci` regroupe :

- le contrôle du code Python (ruff) ;
- la compilation COBOL en dialecte IBM strict, où le moindre avertissement fait échouer la compilation ;
- les tests unitaires COBOL ;
- les tests Python et de propriétés ;
- les scénarios Gherkin ;
- la matrice de traçabilité.

## 5. Pull request

1. Pousser la branche, puis ouvrir la PR vers `main`, en brouillon tant que le travail n'est pas fini.
2. Donner un titre au format Conventional Commits et remplir le modèle de description : règles touchées, ADR, preuves, risques et points non vérifiés.
3. La CI (`.github/workflows/ci.yml`) doit être verte sur ses trois jobs :
   - `titre-pr` ;
   - `construire-et-tester`, sur Ubuntu ;
   - `image-docker`, qui construit l'image et y lance `make ci`.

   La matrice de traçabilité et les fichiers de la démonstration sont publiés comme artefacts de l'exécution.
4. Revue de code : le responsable du projet (`CODEOWNERS`) relit et approuve. Tant qu'il est le seul contributeur, GitHub ne lui permet pas d'approuver ses propres PR. La relecture est alors tracée de deux façons :
   - une revue automatique (`/code-review`) dont les constats sont traités dans la PR ;
   - son commentaire de validation avant la fusion.

   Les remarques sont traitées par de nouveaux commits, pas en réécrivant l'historique pendant la revue.
5. Fusion par « Squash and merge » uniquement : un commit par PR dans `main`, avec un historique linéaire. La branche est supprimée automatiquement après la fusion.

## 6. Versions, environnements et livraison

- Numérotation [SemVer](https://semver.org/lang/fr/) : `0.N.0` pour la fin du lot N jusqu'au lot 5. À partir de la 0.6.0, version mineure pour une nouvelle fonction ou un changement que les clients ou l'exploitation doivent prendre en compte dans leurs échanges, `0.N.P` pour un correctif.
- Le `CHANGELOG.md` suit le format [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Chaque PR ajoute sa ligne dans la section « Non publié ».

| Environnement | Contenu | Accès |
| --- | --- | --- |
| Développement | Branche de travail et sa PR, vérifiées par la CI | Libre |
| Recette | Image `ghcr.io/jn-mond/bancaire-vir:X.Y.Z-rc`, désignée par son empreinte : non-régression complète et chaîne de nuit de démonstration | Automatique après la construction |
| Production | La même image, étiquetée `X.Y.Z` et `latest`, et la release GitHub avec ses preuves | Approbation manuelle du responsable du projet |

Pour livrer, une fois la PR du lot fusionnée :

1. Dans une petite PR (`chore(release): 0.N.0`), renommer la section « Non publié » du CHANGELOG en `[0.N.0] - AAAA-MM-JJ`, puis la fusionner.
2. Poser une étiquette annotée sur ce commit de `main`, puis l'envoyer :
   ```
   git tag -a v0.N.0 -m "Lot N : <sujet>"
   git push origin v0.N.0
   ```
3. Le workflow `release.yml` enchaîne :
   - **construire** : contrôle que l'étiquette est sur `main` et que le CHANGELOG a sa section, lance `make ci` dans l'image, publie l'image candidate avec une attestation de provenance ;
   - **recette** : rejoue la non-régression et la chaîne de nuit sur cette image et garde les preuves ;
   - **production** : attend l'approbation, puis promeut l'image sans la reconstruire et publie la release GitHub (notes, matrice de traçabilité, rapports, preuves de recette).
4. Mettre à jour le rapport du lot avec la version livrée et le lien de la release.

Une étiquette publiée n'est jamais déplacée ni supprimée. Une erreur se corrige par une nouvelle version.

**Correctif d'une version livrée** : en principe, on corrige dans `main` et on livre la version suivante. Si `main` contient déjà des travaux non livrables, on crée `release/0.N` depuis l'étiquette `v0.N.0`. Le correctif y arrive par une PR et y est étiqueté `v0.N.1`, puis il est reporté dans `main` par une autre PR.

## 7. Réglages du dépôt GitHub

Réglages faits par le responsable du projet dans *Settings*. Ils ne se versionnent pas dans le dépôt.

- *General* :
  - n'autoriser que « Allow squash merging », avec comme message par défaut le titre et la description de la PR ;
  - activer « Automatically delete head branches ».
- *Rules* (*ruleset* sur la branche par défaut) :
  - exiger une PR et la résolution des conversations ;
  - exiger la réussite des contrôles `titre-pr`, `construire-et-tester` et `image-docker`, sur une branche à jour ;
  - interdire le force-push et la suppression, sans contournement ;
  - garder le nombre d'approbations à 0 tant que le responsable du projet est seul ; le passer à 1, avec la revue obligatoire du propriétaire du code (`CODEOWNERS`), dès qu'un second contributeur arrive.
- *Rules* (*ruleset* sur les étiquettes `v*`) : interdire la création, la suppression et la mise à jour. Seul un compte autorisé à contourner la règle peut poser une étiquette, donc lancer une livraison ; GitHub le signale alors par « Bypassed rule violations ».
- *Environments* :
  - `recette` : sans approbation, déploiement limité aux étiquettes `v*` ;
  - `production` : approbation obligatoire du responsable du projet, déploiement limité aux étiquettes `v*`.
- *Actions* : permissions du `GITHUB_TOKEN` en lecture seule par défaut (chaque job de release demande lui-même ce dont il a besoin).
- *Code security* :
  - alertes et mises à jour de sécurité Dependabot ;
  - détection des secrets (*secret scanning*) et protection à l'envoi (*push protection*).
