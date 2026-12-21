# language: fr
# Source : ADR 0007 (RG-18, RG-19, RG-22) ; EPC132-08 2025 (guide pain.002
# client-banque) ; EPC115-06 2025 (guide pacs.008 interbancaire) ;
# directive (UE) 2015/2366, art. 78 et 83 (moment de réception, délai
# d'exécution) ; règlement (UE) 260/2012, art. 5 (IBAN seul).
Fonctionnalité: Comptes rendus aux clients et émission vers la place
  À la fin de la chaîne de nuit, la banque envoie au système de compensation
  les virements débités ce jour-là (pacs.008), réglés à leur date
  d'exécution. Elle rend compte au client des seuls virements rejetés
  (pain.002) : une remise entièrement acceptée ne reçoit pas de compte rendu.

  Contexte:
    Étant donné les comptes suivants tenus par la banque :
      | iban                        | statut | solde    | titulaire                  |
      | FR1420041010050500013M02606 | O      | 10000.00 | SAS MAISON VERDIER ET FILS |
    Et le traitement de nuit du 02/12/2026

  @RG-18 @RG-19
  Scénario: Remise entièrement acceptée
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
      | FAC-2026-0119 | 89.90   | BE68539007547034       | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le pacs.008 du jour porte 2 virements pour 1339.90 EUR réglés le 02/12/2026
    Et la banque du bénéficiaire du virement "FAC-2026-0118" a le BIC "DEMCDEF0"
    Et aucun compte rendu pain.002 n'est produit

  @RG-19
  Scénario: Un virement rejeté pour provision insuffisante
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 6000.00 | DE89370400440532013000 | EUR    |
      | FAC-2026-0119 | 6000.00 | BE68539007547034       | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le pacs.008 du jour porte 1 virement pour 6000.00 EUR réglés le 02/12/2026
    Et le compte rendu de la remise "VIR-2026-12-02-0001" rejette le virement "FAC-2026-0119" avec le code "AM04"

  @RG-19
  Scénario: Remise déposée une seconde fois
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | DE89370400440532013000 | EUR    |
    Et la chaîne de nuit s'est exécutée
    Et le traitement de nuit du 03/12/2026
    Quand la même remise est traitée à nouveau
    Alors le compte rendu de la remise "VIR-2026-12-02-0001" rejette toute la remise avec le code "AM05"
    Et aucun pacs.008 n'est produit

  @RG-18
  Scénario: Virement entreposé, réglé le jour de son échéance
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 100.00  | DE89370400440532013000 | EUR    |
    Et une date d'exécution demandée au 05/12/2026
    Quand la chaîne de nuit s'exécute
    Alors aucun pacs.008 n'est produit
    Quand le traitement de nuit du 07/12/2026 s'exécute sans nouvelle remise
    Alors le pacs.008 du jour porte 1 virement pour 100.00 EUR réglés le 07/12/2026

  @RG-22
  Scénario: IBAN seul d'une banque absente de l'annuaire
    Étant donné la remise "VIR-2026-12-02-0001" du compte "FR1420041010050500013M02606" :
      | e2e           | montant | iban                   | devise |
      | FAC-2026-0118 | 1250.00 | NL91ABNA0417164300     | EUR    |
    Quand la chaîne de nuit s'exécute
    Alors le virement "FAC-2026-0118" est rejeté avec le code "RC01" et la règle "RG-22"
    Et le solde du compte "FR1420041010050500013M02606" est de 10000.00 EUR
    Et le compte rendu de la remise "VIR-2026-12-02-0001" rejette le virement "FAC-2026-0118" avec le code "RC01"
