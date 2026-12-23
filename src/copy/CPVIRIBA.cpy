      *----------------------------------------------------------------*
      * CPVIRIBA - PARAMETRES D'APPEL DU SOUS-PROGRAMME SPVIRIBA
      * BANCAIRE-VIR - CONTROLE D'UN IBAN (RG-07, RG-08 VOLET FORMAT)
      *----------------------------------------------------------------*
       01  VIB-PARMS.
      *    IBAN AU FORMAT ELECTRONIQUE, CADRE A GAUCHE, SANS ESPACE
           05 VIB-IBAN              PIC X(34).
      *    COMPTE RENDU : 00 = IBAN VALIDE
           05 VIB-RC                PIC 9(2).
              88 VIB-OK                     VALUE 00.
              88 VIB-VIDE                   VALUE 10.
              88 VIB-PAYS-INCONNU           VALUE 11.
              88 VIB-LONGUEUR-KO            VALUE 12.
              88 VIB-STRUCTURE-KO           VALUE 13.
              88 VIB-CONTROLE-NON-NUM       VALUE 14.
              88 VIB-CLE-KO                 VALUE 15.
              88 VIB-CAR-INTERDIT           VALUE 16.
      *    CODE ISO DE REJET (AC01) OU ESPACES SI VALIDE
           05 VIB-CODE-ISO          PIC X(4).
      *    LIBELLE DU MOTIF, POUR LE JOURNAL ET LE SUPPORT
           05 VIB-LIBELLE           PIC X(40).
