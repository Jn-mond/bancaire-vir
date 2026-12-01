# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5, RG-06.
# R1 EPC125-05 AT-T002 ; R2 EPC132-08 Instructed Amount ; R10 (AM01, AM02).
Fonctionnalité: Contrôle du montant d'un virement SEPA
  Un virement SEPA porte un montant en euros de 0,01 à 999 999 999,99,
  avec deux décimales au plus.

  @RG-06
  Plan du scénario: Montants acceptés
    Quand le virement porte un montant de "<montant>" centimes
    Alors le montant est accepté

    Exemples:
      | montant     | cas                         |
      | 00000000001 | 0,01 euro, minimum          |
      | 00000125000 | 1 250,00 euros, loyer       |
      | 99999999999 | 999 999 999,99 euros, maxi  |

  @RG-06
  Plan du scénario: Montants refusés
    Quand le virement porte un montant de "<montant>" centimes avec l'indicateur "<indic>"
    Alors le montant est refusé avec le code "<code>"

    Exemples:
      | montant     | indic | code | cas                                   |
      | 00000000000 | -     | AM01 | montant nul                           |
      | 99999999999 | O     | AM02 | au-delà du maximum, signalé en entrée |
      | 00000125000 | D     | FF01 | trois décimales dans le message       |
      | 0000012A000 | -     | FF01 | zone corrompue, pas d'abend S0C7      |
