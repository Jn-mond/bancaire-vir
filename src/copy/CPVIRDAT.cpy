      *----------------------------------------------------------------*
      * CPVIRDAT - PARAMETRES D'APPEL DU SOUS-PROGRAMME SPVIRDAT
      * BANCAIRE-VIR - CONTROLE D'UNE DATE ET NUMERO DE JOUR
      *----------------------------------------------------------------*
       01  VDT-PARMS.
      *    DATE AAAAMMJJ A CONTROLER
           05 VDT-DATE              PIC X(8).
           05 VDT-DATE-N REDEFINES VDT-DATE
                                    PIC 9(8).
           05 VDT-DATE-ZONES REDEFINES VDT-DATE.
              10 VDT-AAAA           PIC 9(4).
              10 VDT-MM             PIC 9(2).
              10 VDT-JJ             PIC 9(2).
      *    COMPTE RENDU : 00 = DATE REELLE
           05 VDT-RC                PIC 9(2).
              88 VDT-OK                     VALUE 00.
              88 VDT-NON-NUMERIQUE          VALUE 51.
              88 VDT-ANNEE-KO               VALUE 52.
              88 VDT-MOIS-KO                VALUE 53.
              88 VDT-JOUR-KO                VALUE 54.
      *    NUMERO DE JOUR (1 = 01/01/1601), 0 SI LA DATE EST REFUSEE
           05 VDT-JOUR              PIC S9(9) COMP.
