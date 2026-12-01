# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5, RG-07 et RG-08.
# R1 EPC125-05 §4.3.1 et §5.7 ; R5 registre IBAN SWIFT ; R3 EPC135-18 (AC01).
Fonctionnalité: Contrôle de l'IBAN d'un virement SEPA
  Pour ne transmettre que des virements vers des comptes identifiables,
  la banque du donneur d'ordre vérifie la forme et la clé de chaque IBAN
  avant toute imputation.

  @RG-07
  Scénario: IBAN du bénéficiaire dont la clé est fausse
    Quand le virement est destiné à l'IBAN "FR1420041010050500013M02607"
    Alors l'IBAN est refusé avec le code "AC01"
    Et le motif interne est "15"

  @RG-07
  Plan du scénario: IBAN conformes au registre de leur pays
    Quand le virement est destiné à l'IBAN "<iban>"
    Alors l'IBAN est accepté

    Exemples:
      | iban                        |
      | FR1420041010050500013M02606 |
      | DE89370400440532013000      |
      | GB29NWBK60161331926819      |
      | BE68539007547034            |
      | NL91ABNA0417164300          |

  @RG-07
  Plan du scénario: IBAN non conformes
    Quand le virement est destiné à l'IBAN "<iban>"
    Alors l'IBAN est refusé avec le code "AC01"
    Et le motif interne est "<motif>"

    Exemples:
      | iban                         | motif | cas                         |
      |                              | 10    | IBAN absent                 |
      | XX1234567890123456           | 11    | pays absent du registre     |
      | FR1420041010050500013M0260   | 12    | longueur du pays non tenue  |
      | FR14A0041010050500013M02606  | 13    | lettre dans un segment 5!n  |
      | FRAB20041010050500013M02606  | 14    | clé non numérique           |
      | FR14 20041010050500013M02606 | 16    | espace dans l'IBAN          |

  @RG-08
  Scénario: Le donneur d'ordre est contrôlé de la même façon
    Quand le virement est émis depuis l'IBAN "FR1420041010050500013M02607"
    Alors l'IBAN est refusé avec le code "AC01"
