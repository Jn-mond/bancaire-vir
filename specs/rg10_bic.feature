# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5, RG-10.
# R2 EPC132-08 §1.5.1 ; ISO 9362 ; R3 EPC135-18 (RC01).
Fonctionnalité: Contrôle du format du BIC
  Le BIC est facultatif dans une remise SEPA. S'il est fourni, il doit
  compter 8 ou 11 caractères au format ISO 9362.

  @RG-10
  Plan du scénario: BIC acceptés
    Quand la banque du bénéficiaire est identifiée par le BIC "<bic>"
    Alors le BIC est accepté

    Exemples:
      | bic         | cas                                 |
      | SOGEFRPP    | BIC à 8 caractères                  |
      | CEPAFRPP751 | BIC à 11 caractères, avec agence    |
      | TRNVFRP0    | BIC de test (0 en 8e position)      |

  @RG-10
  Scénario: BIC absent
    Quand la remise ne fournit pas de BIC
    Alors le BIC est accepté

  @RG-10
  Plan du scénario: BIC refusés
    Quand la banque du bénéficiaire est identifiée par le BIC "<bic>"
    Alors le BIC est refusé avec le code "RC01"

    Exemples:
      | bic        | cas                       |
      | SOGEFRPPX  | 9 caractères              |
      | SOGE12PP   | code pays non alphabétique |
      | sogefrpp   | minuscules                |
