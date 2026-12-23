      *----------------------------------------------------------------
      * CPVIRHIS - ENREGISTREMENT DE 200 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRHIS-ENR.
      *    001-008 DATE DU TRAITEMENT, AAAAMMJJ
           05 HIS-DATE-TRT         PIC 9(8).
           05 HIS-MSG-ID           PIC X(35).
           05 HIS-E2E-ID           PIC X(35).
           05 HIS-DBTR-IBAN        PIC X(34).
           05 HIS-CDTR-IBAN        PIC X(34).
           05 HIS-MONTANT          PIC 9(9)V9(2).
           05 HIS-SOLDE-AVANT      PIC S9(13)V9(2)
                                SIGN LEADING SEPARATE.
           05 HIS-SOLDE-APRES      PIC S9(13)V9(2)
                                SIGN LEADING SEPARATE.
           05 HIS-DATE-EXEC        PIC 9(8).
           05 FILLER               PIC X(3).
