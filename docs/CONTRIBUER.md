# Processus de développement et de livraison

Ce document fixe la façon dont une modification arrive dans `main` puis dans une version livrée. Il s'applique à tous : au responsable du projet, aux contributeurs et aux assistants de développement.

## 1. Principes

- `main` est toujours livrable : chaque commit y passe toute la vérification.
- Rien n'arrive dans `main` sans une pull request (PR) dont la CI est verte et qui a été relue.
- Une PR traite un seul sujet : un lot, un incrément de lot, un correctif ou un changement d'outillage.
- Pour toute règle de gestion nouvelle ou modifiée, on écrit d'abord ses tests, puis le code (voir [la méthode du README](../README.md#méthode)).
- Toute décision d'architecture ou d'interprétation d'une règle fait l'objet d'un ADR (`docs/adr/`).

## 2. Branches

| Branche | Usage |
| --- | --- |
| `main` | Branche protégée, livrable. Pas de commit direct, pas de force-push |
| `lotN-<sujet>` | Un lot ou un incrément de lot, par exemple `lot4-sorties-iso20022` |
| `correctif-<sujet>` | Correction d'une anomalie |
| `processus-<sujet>`, `outillage-<sujet>` | CI, outils, documentation du processus |

Une branche part de `main` à jour et ne vit que le temps de sa PR. Avant de demander la fusion, on la remet à jour sur `main` par un rebase, puis on relance la vérification.

## 3. Commits

- Messages en français. Une première ligne de 72 caractères au plus, qui dit ce qui change (« Lot 4 terminé : sorties pain.002 et pacs.008 »), puis une ligne vide et le détail si besoin.
- Chaque commit compile et passe ses tests : on peut lancer `git bisect` sur l'historique.
- Aucun secret, aucune donnée réelle : les jeux de données sont synthétiques (voir le README).
- Un commit écrit avec un assistant le mentionne par une ligne `Co-Authored-By:`.

## 4. Vérification locale avant d'envoyer

Dans l'image Docker du projet, environnement de référence :

```
docker build -t bancaire-vir .
docker run --rm -v "$PWD:/app" bancaire-vir make clean ci
docker run --rm -v "$PWD:/app" bancaire-vir make chaine-demo
```

`make ci` regroupe le contrôle du code Python (ruff), la compilation COBOL en dialecte IBM strict, les tests unitaires COBOL, les tests Python et de propriétés, les scénarios Gherkin et la matrice de traçabilité. Le moindre avertissement COBOL fait échouer la compilation.

## 5. Pull request

1. Pousser la branche, puis ouvrir la PR vers `main`, en brouillon tant que le travail n'est pas fini.
2. Remplir le modèle de description : règles touchées, ADR, preuves, risques et points non vérifiés.
3. La CI (`.github/workflows/ci.yml`) doit être verte sur ses deux jobs :
   - `construire-et-tester`, sur Ubuntu ;
   - `image-docker`, qui construit l'image et y lance `make ci`.

   La matrice de traçabilité et les fichiers de la démonstration sont publiés comme artefacts de l'exécution.
4. Revue de code : le responsable du projet (`CODEOWNERS`) relit et approuve. Tant qu'il est le seul contributeur, GitHub ne lui permet pas d'approuver ses propres PR : la relecture est alors tracée par une revue automatique (`/code-review`) dont les constats sont traités dans la PR, et par son commentaire de validation avant la fusion. Les remarques sont traitées par de nouveaux commits, pas par réécriture de l'historique pendant la revue.
5. Fusion par « Squash and merge » pour un incrément, par « Rebase and merge » pour un lot dont les commits racontent les étapes. La branche est supprimée après la fusion.

## 6. Versions et livraison

- Numérotation [SemVer](https://semver.org/lang/fr/) : `0.N.0` pour la fin du lot N tant que le projet n'est pas publié (lot 5), `0.N.P` pour un correctif.
- Le `CHANGELOG.md` suit le format [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/). Chaque PR ajoute sa ligne dans la section « Non publié ».

Pour livrer, une fois la PR du lot fusionnée :

1. Dans une petite PR, renommer la section « Non publié » du CHANGELOG en `[0.N.0] - AAAA-MM-JJ`, puis la fusionner.
2. Poser une étiquette annotée sur le commit de `main` : `git tag -a v0.N.0 -m "Lot N : <sujet>"`, puis `git push origin v0.N.0`.
3. Le workflow `release.yml` vérifie que l'étiquette est sur `main` et que le CHANGELOG a sa section. Il relance toute la vérification et publie la release GitHub avec ses preuves : matrice de traçabilité, rapports de lots, archive de la démonstration.
4. Mettre à jour le rapport du lot pour indiquer le passage de la CI GitHub et la version livrée.

Une étiquette publiée n'est jamais déplacée ni supprimée. Une erreur se corrige par une nouvelle version.

## 7. Réglages du dépôt GitHub

Réglages faits par le responsable du projet dans *Settings*. Ils ne se versionnent pas dans le dépôt.

- *Branches* : règle de protection (ou *ruleset*) sur `main` qui exige une PR, la réussite des contrôles `construire-et-tester` et `image-docker` sur une branche à jour, et la résolution des conversations. Elle interdit le force-push et la suppression, y compris aux administrateurs. Le nombre d'approbations exigé reste à 0 tant que le responsable du projet est seul ; il passe à 1, avec la revue obligatoire du propriétaire du code (`CODEOWNERS`), dès qu'un second contributeur arrive.
- *Tags* : règle qui protège `v*` contre la suppression et la mise à jour.
- *Actions* : permissions du `GITHUB_TOKEN` en lecture seule par défaut (le workflow de release demande lui-même l'écriture).
- *Code security* : alertes et mises à jour de sécurité Dependabot activées, détection des secrets (*secret scanning*) et protection à l'envoi (*push protection*) activées.
- *General* : suppression automatique des branches après fusion.
