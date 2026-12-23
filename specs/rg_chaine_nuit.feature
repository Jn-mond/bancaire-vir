# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5 (RG-02, RG-05,
# RG-09, RG-14, RG-15, RG-16, RG-20, RG-21) ; R4 EPC125-05 (calendrier T2,
# communiqué BCE du 14/12/2000) ; R10 ISO 20022 External Code Sets.
Fonctionnalité: Traitement de nuit des virements SEPA émis
  La chaîne contrôle chaque virement de la remise, débite le compte du
  donneur d'ordre et prépare l'émission. Tout virement entré ressort émis,
  entreposé ou rejeté, en nombre comme en montant.

  Contexte:
    Étant donné les comptes suivants tenus par la banque :
      | iban                        | statut | solde    | titulaire                     |
      | FR1420041010050500013M02606 | O      | 10000.00 | SAS MAISON VERDIER ET FILS    |
      | FR7630006000011234567890189 | C      | 0.00     | SARL ANCIENNE ENSEIGNE        |
      | FR7630004000031234567890143 | B      | 500.00   | SCI LES TERRASSES DE LA MARNE |
    Et le traitement de nuit du 02/12/2026

  @RG-15 @RG-20
  Scénario: Remise acceptée, compte débité
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
      | FAC-2026-0119 | 89.90   | BE68539007547034       | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors 2 virements sont émis
    Et le solde du compte "FR1420041010050500013M02606" est de 8660.10 EUR
    Et le bouclage de la chaîne est juste

  @RG-05
  Scénario: Virement libellé dans une autre devise
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | USD    |
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est rejeté avec le code "AM03" et la règle "RG-05"
    Et le solde du compte "FR1420041010050500013M02606" est de 10000.00 EUR

  @RG-09
  Plan du scénario: Compte du donneur d'ordre inutilisable
    Étant donné la remise "VIR-2026-12-02-0001" du compte "<compte>" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 100.00  | DE89370400440532013000 | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est rejeté avec le code "<code>" et la règle "RG-09"

    Exemples:
      | compte                      | code |
      | FR7630006000011234567890189 | AC04 |
      | FR7630004000031234567890143 | AC06 |

  @RG-15
  Scénario: Provision insuffisante
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant  | iban                   | devise |
      | FAC-2026-0118 | 10000.01 | DE89370400440532013000 | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est rejeté avec le code "AM04" et la règle "RG-15"
    Et le solde du compte "FR1420041010050500013M02606" est de 10000.00 EUR

  @RG-15 @RG-16 @RG-20
  Scénario: Un virement en attente passe avant la remise du jour
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 8000.00 | DE89370400440532013000 | EUR    |
    Et une date d'exécution demandée au 03/12/2026
    Et la chaîne de nuit s'est exécutée
    Et le traitement de nuit du 03/12/2026
    Et la remise "VIR-2026-12-03-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0125 | 5000.00 | BE68539007547034       | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors 1 virement est émis
    Et le virement "FAC-2026-0125" est rejeté avec le code "AM04" et la règle "RG-15"
    Et le solde du compte "FR1420041010050500013M02606" est de 2000.00 EUR
    Et le bouclage de la chaîne est juste

  @RG-14
  Scénario: Même virement présenté le lendemain dans une autre remise
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
    Et la chaîne de nuit s'est exécutée
    Et le traitement de nuit du 03/12/2026
    Et la remise "VIR-2026-12-03-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est rejeté avec le code "AM05" et la règle "RG-14"
    Et le solde du compte "FR1420041010050500013M02606" est de 8750.00 EUR

  @RG-02
  Scénario: Remise déposée une seconde fois
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
      | FAC-2026-0119 | 89.90   | BE68539007547034       | EUR    |
    Et la chaîne de nuit s'est exécutée
    Et le traitement de nuit du 03/12/2026
    Quand la même remise est traitée à nouveau
    Alors toute la remise est rejetée par la chaîne avec le code "AM05" et la règle "RG-02"
    Et le solde du compte "FR1420041010050500013M02606" est de 8660.10 EUR

  @RG-16
  Scénario: Exécution demandée un samedi
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 100.00  | DE89370400440532013000 | EUR    |
    Et une date d'exécution demandée au 05/12/2026
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est entreposé jusqu'au 07/12/2026
    Et le solde du compte "FR1420041010050500013M02606" est de 10000.00 EUR
    Quand le traitement de nuit du 07/12/2026 s'exécute sans nouvelle remise
    Alors 1 virement est émis
    Et le solde du compte "FR1420041010050500013M02606" est de 9900.00 EUR

  @RG-21
  Scénario: Reprise après un incident en fin de chaîne
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
    Et la chaîne de nuit s'est arrêtée avant l'étape "STEP050"
    Quand la chaîne de nuit est relancée
    Alors 1 virement est émis
    Et le solde du compte "FR1420041010050500013M02606" est de 8750.00 EUR
