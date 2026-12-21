## Objet

<!-- Lot ou correctif concerné, en une ou deux phrases. -->

## Règles de gestion

<!-- Règles RG-xx livrées, modifiées ou touchées. « Aucune » si la PR ne change
pas le comportement métier. -->

| Règle | Changement | Tests |
| --- | --- | --- |
| RG-xx | | |

## Décisions

<!-- ADR ajoutés ou modifiés (docs/adr/). -->

## Preuves

- [ ] `make ci` vert dans l'image Docker du projet (sortie résumée ci-dessous)
- [ ] Tests écrits avant le code pour toute règle nouvelle ou modifiée
- [ ] `make trace` : aucune règle livrée sans test
- [ ] Rapport de lot mis à jour (`docs/rapports/`) et entrée ajoutée au `CHANGELOG.md`
- [ ] Copybooks et table IBAN régénérés si leur source a changé

```
<!-- Résumé de make ci : tests COBOL, pytest, Gherkin, traçabilité. -->
```

## Risques et points non vérifiés

<!-- Ce qui n'a pas pu être vérifié, effets de bord connus, reprise. -->
