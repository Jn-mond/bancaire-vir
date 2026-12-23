      *----------------------------------------------------------------*
      * CPVIRBIC - PARAMETRES D'APPEL DU SOUS-PROGRAMME SPVIRBIC
      * BANCAIRE-VIR - CONTROLE DU FORMAT D'UN BIC (RG-10)
      *----------------------------------------------------------------*
       01  VBC-PARMS.
      *    BIC CADRE A GAUCHE, 8 OU 11 CARACTERES, ESPACES SI ABSENT
           05 VBC-BIC               PIC X(11).
      *    O = BIC FOURNI, N = BIC ABSENT (LE BIC EST FACULTATIF)
           05 VBC-PRESENT           PIC X(1).
              88 VBC-FOURNI                 VALUE 'O'.
              88 VBC-ABSENT                 VALUE 'N'.
      *    COMPTE RENDU : 00 = BIC VALIDE OU ABSENT
           05 VBC-RC                PIC 9(2).
              88 VBC-OK                     VALUE 00.
              88 VBC-LONGUEUR-KO            VALUE 41.
              88 VBC-FORMAT-KO              VALUE 42.
           05 VBC-CODE-ISO          PIC X(4).
           05 VBC-LIBELLE           PIC X(40).
