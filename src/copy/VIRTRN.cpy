      *----------------------------------------------------------------
      * VIRTRN - ENREGISTREMENT DE 610 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRTRN-ENR.
      *    001-035 GRPHDR/MSGID
           05 TRN-MSG-ID           PIC X(35).
      *    036-070 PMTINF/PMTINFID
           05 TRN-PMTINF-ID        PIC X(35).
      *    071-077 RANG DE LA TRANSACTION DANS LE FICHIER
           05 TRN-SEQ              PIC 9(7).
      *    078-080 PMTINF/PMTMTD
           05 TRN-PMT-MTD          PIC X(3).
      *    081-084 PMTTPINF/SVCLVL/CD
           05 TRN-SVC-LVL          PIC X(4).
      *    085-088 CHRGBR
           05 TRN-CHRG-BR          PIC X(4).
      *    089-096 REQDEXCTNDT/DT, AAAAMMJJ
           05 TRN-REQ-DATE         PIC 9(8).
      *    097-166 DBTR/NM
           05 TRN-DBTR-NAME        PIC X(70).
      *    167-167 S STRUCT., H HYBRIDE, U NON STRUCT.
           05 TRN-DBTR-ADR-TYP     PIC X(1).
      *    168-202 DBTR/PSTLADR/TWNNM
           05 TRN-DBTR-TOWN        PIC X(35).
      *    203-204 DBTR/PSTLADR/CTRY
           05 TRN-DBTR-CTRY        PIC X(2).
      *    205-238 DBTRACCT/ID/IBAN
           05 TRN-DBTR-IBAN        PIC X(34).
      *    239-249 DBTRAGT/FININSTNID/BICFI
           05 TRN-DBTR-BIC         PIC X(11).
      *    250-284 PMTID/ENDTOENDID
           05 TRN-E2E-ID           PIC X(35).
      *    285-287 INSTDAMT/@CCY
           05 TRN-CCY              PIC X(3).
      *    288-298 INSTDAMT
           05 TRN-AMOUNT           PIC 9(9)V9(2).
      *    299-309 CDTRAGT/FININSTNID/BICFI
           05 TRN-CDTR-BIC         PIC X(11).
      *    310-379 CDTR/NM
           05 TRN-CDTR-NAME        PIC X(70).
      *    380-380 COMME TRN-DBTR-ADR-TYP
           05 TRN-CDTR-ADR-TYP     PIC X(1).
      *    381-415 CDTR/PSTLADR/TWNNM
           05 TRN-CDTR-TOWN        PIC X(35).
      *    416-417 CDTR/PSTLADR/CTRY
           05 TRN-CDTR-CTRY        PIC X(2).
      *    418-451 CDTRACCT/ID/IBAN
           05 TRN-CDTR-IBAN        PIC X(34).
      *    452-591 RMTINF/USTRD
           05 TRN-RMT-USTRD        PIC X(140).
      *    592-593 OCCURRENCES DE USTRD RECUES
           05 TRN-RMT-COUNT        PIC 9(2).
      *    594-594 D PLUS DE 2 DECIMALES, O DEPASSEMENT
           05 TRN-AMT-FLAG         PIC X(1).
      *    595-595 D/C NOM DONNEUR/BENEF. > 70 CAR.
           05 TRN-NOM-FLAG         PIC X(1).
      *    596-596 R REMISE DU JOUR, E SORTIE D'ENTREPOT
           05 TRN-ORIGINE          PIC X(1).
      *    597-604 DATE D'EXECUTION RETENUE (VIRCTL)
           05 TRN-DATE-EXEC        PIC 9(8).
           05 FILLER               PIC X(6).
