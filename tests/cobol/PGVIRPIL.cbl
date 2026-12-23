       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRPIL.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - PILOTE DE TEST DES MODULES DE CONTROLE
      * LIT LE FICHIER DU DD VIRDEM, UNE DEMANDE PAR ENREGISTREMENT DE
      * 200 OCTETS :
      *   IBAN;<IBAN>                    -> SPVIRIBA (RG-07, RG-08)
      *   BIC ;<BIC>                     -> SPVIRBIC  (RG-10)
      *   MNT ;<MONTANT 9(9)V99><INDIC>  -> SPVIRMNT  (RG-06)
      *   CARL;<TEXTE LIBRE>             -> SPVIRCAR  (RG-12)
      *   CARI;<IDENTIFIANT>             -> SPVIRCAR  (RG-12)
      *   DATE;<AAAAMMJJ>                -> SPVIRDAT  (RG-16)
      * ECRIT POUR CHAQUE DEMANDE : FONCTION;RC;CODE-ISO;POSITION
      * UTILISE PAR LES TESTS DE PROPRIETES ET LES SCENARIOS GHERKIN.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-DEM ASSIGN TO VIRDEM
                  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-DEM.
       DATA DIVISION.
       FILE SECTION.
       FD  F-DEM RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                 RECORD CONTAINS 200 CHARACTERS.
       01  PI-LIGNE.
           05 PI-FONCTION           PIC X(4).
           05 FILLER                PIC X(1).
           05 PI-DONNEE             PIC X(195).
       WORKING-STORAGE SECTION.
       01  FS-DEM                   PIC X(2).
           88 PI-LU                 VALUE '00'.
           88 PI-FIN                VALUE '10'.
       01  PI-RC                    PIC 9(2).
       01  PI-ISO                   PIC X(4).
       01  PI-POSITION              PIC 9(3).
       COPY CPVIRIBA.
       COPY CPVIRBIC.
       COPY CPVIRMNT.
       COPY CPVIRCAR.
       COPY CPVIRDAT.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT F-DEM
           IF NOT PI-LU
              DISPLAY 'PGVIRPIL - OUVERTURE VIRDEM, STATUT ' FS-DEM
              MOVE 12 TO RETURN-CODE
              GOBACK
           END-IF
           READ F-DEM
           PERFORM UNTIL NOT PI-LU
              PERFORM 1000-TRAITER-DEMANDE
              READ F-DEM
           END-PERFORM
           IF NOT PI-FIN
              DISPLAY 'PGVIRPIL - LECTURE VIRDEM, STATUT ' FS-DEM
              MOVE 12 TO RETURN-CODE
           END-IF
           CLOSE F-DEM
           GOBACK.

       1000-TRAITER-DEMANDE.
           MOVE 0 TO PI-POSITION
           EVALUATE PI-FONCTION
              WHEN 'IBAN'
                 MOVE PI-DONNEE (1:34) TO VIB-IBAN
                 CALL 'SPVIRIBA' USING VIB-PARMS
                 MOVE VIB-RC       TO PI-RC
                 MOVE VIB-CODE-ISO TO PI-ISO
              WHEN 'BIC '
                 MOVE PI-DONNEE (1:11) TO VBC-BIC
                 CALL 'SPVIRBIC' USING VBC-PARMS
                 MOVE VBC-RC       TO PI-RC
                 MOVE VBC-CODE-ISO TO PI-ISO
              WHEN 'MNT '
                 MOVE PI-DONNEE (1:11) TO VMT-MONTANT-X
                 MOVE PI-DONNEE (12:1) TO VMT-INDIC
                 CALL 'SPVIRMNT' USING VMT-PARMS
                 MOVE VMT-RC       TO PI-RC
                 MOVE VMT-CODE-ISO TO PI-ISO
              WHEN 'CARL'
              WHEN 'CARI'
                 MOVE PI-FONCTION (4:1) TO VCR-TYPE
                 MOVE PI-DONNEE (1:140) TO VCR-TEXTE
                 CALL 'SPVIRCAR' USING VCR-PARMS
                 MOVE VCR-RC       TO PI-RC
                 MOVE VCR-CODE-ISO TO PI-ISO
                 MOVE VCR-POSITION TO PI-POSITION
              WHEN 'DATE'
                 MOVE PI-DONNEE (1:8) TO VDT-DATE
                 CALL 'SPVIRDAT' USING VDT-PARMS
                 MOVE VDT-RC       TO PI-RC
                 MOVE SPACES       TO PI-ISO
              WHEN OTHER
                 MOVE 99     TO PI-RC
                 MOVE '????' TO PI-ISO
           END-EVALUATE
           DISPLAY PI-FONCTION ';' PI-RC ';' PI-ISO ';' PI-POSITION.
