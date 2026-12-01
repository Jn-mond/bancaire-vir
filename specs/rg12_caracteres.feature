# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5, RG-12.
# R2 EPC132-08 §1.4 : jeu de caractères latin et règles du caractère « / ».
Fonctionnalité: Jeu de caractères des remises SEPA
  Les textes d'une remise SEPA n'utilisent que le jeu latin de l'EPC.
  Les références et identifiants ne commencent ni ne finissent par « / »
  et ne contiennent pas « // ».

  @RG-12
  Plan du scénario: Textes libres
    Quand le motif du virement est "<motif>"
    Alors le texte est <verdict>

    Exemples:
      | motif                              | verdict                      |
      | FACTURE 2026-118 (SOLDE) : MERCI.  | accepté                      |
      | Loyer decembre 2026 - Lot 4B       | accepté                      |
      | REF CLIENT A/B/                    | accepté                      |
      | DUPONT & FILS                      | refusé en position 8         |
      | Loyer décembre                     | refusé en position 8         |

  @RG-12
  Plan du scénario: Identifiants de bout en bout
    Quand l'identifiant de bout en bout est "<identifiant>"
    Alors le texte est <verdict>

    Exemples:
      | identifiant         | verdict                          |
      | VIR-2026-12-000001  | accepté                          |
      | VIR/2026/0001       | accepté                          |
      | /VIR-0001           | refusé en position 1             |
      | VIR-0001/           | refusé en position 9             |
      | VIR//0001           | refusé en position 4             |
