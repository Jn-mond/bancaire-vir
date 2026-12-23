      *----------------------------------------------------------------*
      * CPVIRMNT - PARAMETRES D'APPEL DU SOUS-PROGRAMME SPVIRMNT
      * BANCAIRE-VIR - CONTROLE DU MONTANT D'UN VIREMENT (RG-06)
      *----------------------------------------------------------------*
       01  VMT-PARMS.
      *    MONTANT EN EUROS, 2 DECIMALES IMPLICITES (TRN-AMOUNT)
           05 VMT-MONTANT           PIC 9(9)V99.
           05 VMT-MONTANT-X REDEFINES VMT-MONTANT
                                    PIC X(11).
      *    INDICATEUR DE L'ADAPTATEUR D'ENTREE (TRN-AMT-FLAG)
      *    ESPACE = MONTANT PORTE TEL QUEL
      *    D      = PLUS DE 2 DECIMALES DANS LE MESSAGE
      *    O      = MONTANT SUPERIEUR A LA CAPACITE DE LA ZONE
           05 VMT-INDIC             PIC X(1).
              88 VMT-INDIC-VALIDE           VALUES ' ' 'D' 'O'.
              88 VMT-INDIC-DECIMALES        VALUE 'D'.
              88 VMT-INDIC-CAPACITE         VALUE 'O'.
      *    COMPTE RENDU : 00 = MONTANT VALIDE
           05 VMT-RC                PIC 9(2).
              88 VMT-OK                     VALUE 00.
              88 VMT-NUL                    VALUE 31.
              88 VMT-DEPASSEMENT            VALUE 32.
              88 VMT-DECIMALES-KO           VALUE 33.
              88 VMT-NON-NUMERIQUE          VALUE 34.
              88 VMT-INDIC-INCONNU          VALUE 35.
           05 VMT-CODE-ISO          PIC X(4).
           05 VMT-LIBELLE           PIC X(40).
