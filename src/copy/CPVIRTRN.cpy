      *----------------------------------------------------------------
      * CPVIRTRN - ENREGISTREMENT DE 2000 OCTETS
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
      *    597-604 DATE D'EXECUTION RETENUE (PGVIRCTL)
           05 TRN-DATE-EXEC        PIC 9(8).
      *    605-608 FORMAT DE L'ENREGISTREMENT
           05 TRN-FORMAT           PIC X(4).
              88 TRN-FORMAT-OK     VALUE '0002'.
      *    609-678 DBTR/PSTLADR/DEPT
           05 TRN-DBTR-DEPT        PIC X(70).
      *    679-748 DBTR/PSTLADR/SUBDEPT
           05 TRN-DBTR-SUB-DEPT    PIC X(70).
      *    749-818 DBTR/PSTLADR/STRTNM
           05 TRN-DBTR-STREET      PIC X(70).
      *    819-834 DBTR/PSTLADR/BLDGNB
           05 TRN-DBTR-BLDG-NB     PIC X(16).
      *    835-869 DBTR/PSTLADR/BLDGNM
           05 TRN-DBTR-BLDG-NAME   PIC X(35).
      *    870-939 DBTR/PSTLADR/FLR
           05 TRN-DBTR-FLOOR       PIC X(70).
      *    940-955 DBTR/PSTLADR/PSTBX
           05 TRN-DBTR-PO-BOX      PIC X(16).
      *    956-1025 DBTR/PSTLADR/ROOM
           05 TRN-DBTR-ROOM        PIC X(70).
      *    1026-1041 DBTR/PSTLADR/PSTCD
           05 TRN-DBTR-POST-CD     PIC X(16).
      *    1042-1076 DBTR/PSTLADR/TWNLCTNNM
           05 TRN-DBTR-TOWN-LOC    PIC X(35).
      *    1077-1111 DBTR/PSTLADR/DSTRCTNM
           05 TRN-DBTR-DISTRICT    PIC X(35).
      *    1112-1146 DBTR/PSTLADR/CTRYSUBDVSN
           05 TRN-DBTR-CTRY-SUB    PIC X(35).
      *    1147-1216 DBTR/PSTLADR/ADRLINE
           05 TRN-DBTR-ADR-LINE-1  PIC X(70).
      *    1217-1286 DBTR/PSTLADR/ADRLINE
           05 TRN-DBTR-ADR-LINE-2  PIC X(70).
      *    1287-1356 CDTR/PSTLADR/DEPT
           05 TRN-CDTR-DEPT        PIC X(70).
      *    1357-1426 CDTR/PSTLADR/SUBDEPT
           05 TRN-CDTR-SUB-DEPT    PIC X(70).
      *    1427-1496 CDTR/PSTLADR/STRTNM
           05 TRN-CDTR-STREET      PIC X(70).
      *    1497-1512 CDTR/PSTLADR/BLDGNB
           05 TRN-CDTR-BLDG-NB     PIC X(16).
      *    1513-1547 CDTR/PSTLADR/BLDGNM
           05 TRN-CDTR-BLDG-NAME   PIC X(35).
      *    1548-1617 CDTR/PSTLADR/FLR
           05 TRN-CDTR-FLOOR       PIC X(70).
      *    1618-1633 CDTR/PSTLADR/PSTBX
           05 TRN-CDTR-PO-BOX      PIC X(16).
      *    1634-1703 CDTR/PSTLADR/ROOM
           05 TRN-CDTR-ROOM        PIC X(70).
      *    1704-1719 CDTR/PSTLADR/PSTCD
           05 TRN-CDTR-POST-CD     PIC X(16).
      *    1720-1754 CDTR/PSTLADR/TWNLCTNNM
           05 TRN-CDTR-TOWN-LOC    PIC X(35).
      *    1755-1789 CDTR/PSTLADR/DSTRCTNM
           05 TRN-CDTR-DISTRICT    PIC X(35).
      *    1790-1824 CDTR/PSTLADR/CTRYSUBDVSN
           05 TRN-CDTR-CTRY-SUB    PIC X(35).
      *    1825-1894 CDTR/PSTLADR/ADRLINE
           05 TRN-CDTR-ADR-LINE-1  PIC X(70).
      *    1895-1964 CDTR/PSTLADR/ADRLINE
           05 TRN-CDTR-ADR-LINE-2  PIC X(70).
      *    1965-1968 ESPACES DE DEBUT ET DE FIN, DDFF
           05 TRN-MSG-ID-BORDS     PIC X(4).
      *    1969-1972 ESPACES DE DEBUT ET DE FIN, DDFF
           05 TRN-PMTINF-ID-BORDS  PIC X(4).
      *    1973-1976 ESPACES DE DEBUT ET DE FIN, DDFF
           05 TRN-E2E-ID-BORDS     PIC X(4).
           05 FILLER               PIC X(24).
