       IDENTIFICATION DIVISION.
       PROGRAM-ID. VIRBCL.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - BOUCLAGE DE LA CHAINE (STEP050 DU JOB VIRJ0100)
      *
      * RG-20 : TOUT VIREMENT ENTRE DANS LA CHAINE EN RESSORT EMIS,
      * ENTREPOSE OU REJETE, EN NOMBRE COMME EN MONTANT.
      *
      * ENTREES : VIRTRN  VIREMENTS ENTRES (REMISE + SORTIES D'ENTREPOT)
      *           VIREMI  VIREMENTS EMIS
      *           VIRATT  VIREMENTS ENTREPOSES
      *           VIRREJC REJETS DU CONTROLE (UN REJET F COMPTE NB-TX)
      *           VIRREJI REJETS DE L'IMPUTATION
      * SORTIE  : COMPTE RENDU SUR SYSOUT, UNE LIGNE PAR TOTAL
      * CODE RETOUR : 0 BOUCLAGE JUSTE, 12 ERREUR TECHNIQUE,
      *               16 BOUCLAGE FAUX (LA CHAINE S'ARRETE).
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-TRN  ASSIGN TO VIRTRN  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-TRN.
           SELECT F-EMI  ASSIGN TO VIREMI  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-EMI.
           SELECT F-ATT  ASSIGN TO VIRATT  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-ATT.
           SELECT F-REJC ASSIGN TO VIRREJC ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJC.
           SELECT F-REJI ASSIGN TO VIRREJI ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJI.
       DATA DIVISION.
       FILE SECTION.
       FD  F-TRN  RECORDING MODE IS F RECORD CONTAINS 610 CHARACTERS.
       01  TRN-ENR-F                PIC X(610).
       FD  F-EMI  RECORDING MODE IS F RECORD CONTAINS 610 CHARACTERS.
       01  EMI-ENR-F                PIC X(610).
       FD  F-ATT  RECORDING MODE IS F RECORD CONTAINS 610 CHARACTERS.
       01  ATT-ENR-F                PIC X(610).
       FD  F-REJC RECORDING MODE IS F RECORD CONTAINS 150 CHARACTERS.
       01  REJC-ENR-F               PIC X(150).
       FD  F-REJI RECORDING MODE IS F RECORD CONTAINS 150 CHARACTERS.
       01  REJI-ENR-F               PIC X(150).
       WORKING-STORAGE SECTION.
       01  FS-TRN                   PIC X(2).
       01  FS-EMI                   PIC X(2).
       01  FS-ATT                   PIC X(2).
       01  FS-REJC                  PIC X(2).
       01  FS-REJI                  PIC X(2).
       01  W-RC                     PIC 9(2) VALUE 0.
           88 W-ERREUR-TECHNIQUE    VALUE 12.
       COPY VIRTRN.
       COPY VIRREJ.
       01  W-TOTAUX.
           05 W-ENTREE-NB           PIC 9(7)       VALUE 0.
           05 W-ENTREE-MT           PIC 9(13)V9(2) VALUE 0.
           05 W-EMIS-NB             PIC 9(7)       VALUE 0.
           05 W-EMIS-MT             PIC 9(13)V9(2) VALUE 0.
           05 W-ATT-NB              PIC 9(7)       VALUE 0.
           05 W-ATT-MT              PIC 9(13)V9(2) VALUE 0.
           05 W-REJ-NB              PIC 9(7)       VALUE 0.
           05 W-REJ-MT              PIC 9(13)V9(2) VALUE 0.
           05 W-SORTIE-NB           PIC 9(7)       VALUE 0.
           05 W-SORTIE-MT           PIC 9(13)V9(2) VALUE 0.
       01  W-NB                     PIC 9(7).
       01  W-MT                     PIC 9(13)V9(2).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT F-TRN F-EMI F-ATT F-REJC F-REJI
           IF FS-TRN NOT = '00' OR FS-EMI NOT = '00'
              OR FS-ATT NOT = '00' OR FS-REJC NOT = '00'
              OR FS-REJI NOT = '00'
              DISPLAY 'VIRBCL - ERREUR A L''OUVERTURE DES FICHIERS'
              MOVE 12 TO W-RC
           ELSE
              PERFORM 1000-TOTALISER-ENTREE
              PERFORM 2000-TOTALISER-EMIS
              PERFORM 3000-TOTALISER-ENTREPOSES
              PERFORM 4000-TOTALISER-REJETS
              PERFORM 5000-COMPARER
           END-IF
           CLOSE F-TRN F-EMI F-ATT F-REJC F-REJI
           MOVE W-RC TO RETURN-CODE
           GOBACK.

      *    LES MONTANTS NON NUMERIQUES (REJETS RG-06) COMPTENT POUR 0,
      *    COMME DANS LE REJET QUI LES PORTE
       1000-TOTALISER-ENTREE.
           READ F-TRN INTO VIRTRN-ENR
           PERFORM UNTIL FS-TRN NOT = '00'
              ADD 1 TO W-ENTREE-NB
              IF TRN-AMOUNT IS NUMERIC
                 ADD TRN-AMOUNT TO W-ENTREE-MT
              END-IF
              READ F-TRN INTO VIRTRN-ENR
           END-PERFORM
           MOVE W-ENTREE-NB TO W-NB
           MOVE W-ENTREE-MT TO W-MT
           DISPLAY 'VIRBCL;ENTREE;' W-NB ';' W-MT.

       2000-TOTALISER-EMIS.
           READ F-EMI INTO VIRTRN-ENR
           PERFORM UNTIL FS-EMI NOT = '00'
              ADD 1 TO W-EMIS-NB
              ADD TRN-AMOUNT TO W-EMIS-MT
              READ F-EMI INTO VIRTRN-ENR
           END-PERFORM
           MOVE W-EMIS-NB TO W-NB
           MOVE W-EMIS-MT TO W-MT
           DISPLAY 'VIRBCL;EMIS;' W-NB ';' W-MT.

       3000-TOTALISER-ENTREPOSES.
           READ F-ATT INTO VIRTRN-ENR
           PERFORM UNTIL FS-ATT NOT = '00'
              ADD 1 TO W-ATT-NB
              ADD TRN-AMOUNT TO W-ATT-MT
              READ F-ATT INTO VIRTRN-ENR
           END-PERFORM
           MOVE W-ATT-NB TO W-NB
           MOVE W-ATT-MT TO W-MT
           DISPLAY 'VIRBCL;ENTREPOSES;' W-NB ';' W-MT.

       4000-TOTALISER-REJETS.
           READ F-REJC INTO VIRREJ-ENR
           PERFORM UNTIL FS-REJC NOT = '00'
              PERFORM 4100-CUMULER-REJET
              READ F-REJC INTO VIRREJ-ENR
           END-PERFORM
           READ F-REJI INTO VIRREJ-ENR
           PERFORM UNTIL FS-REJI NOT = '00'
              PERFORM 4100-CUMULER-REJET
              READ F-REJI INTO VIRREJ-ENR
           END-PERFORM
           MOVE W-REJ-NB TO W-NB
           MOVE W-REJ-MT TO W-MT
           DISPLAY 'VIRBCL;REJETES;' W-NB ';' W-MT.

       4100-CUMULER-REJET.
           IF REJ-NIVEAU = 'T'
              ADD 1 TO W-REJ-NB
           ELSE
              ADD REJ-NB-TX TO W-REJ-NB
           END-IF
           ADD REJ-MONTANT TO W-REJ-MT.

       5000-COMPARER.
           MOVE W-EMIS-NB TO W-SORTIE-NB
           ADD W-ATT-NB TO W-SORTIE-NB
           ADD W-REJ-NB TO W-SORTIE-NB
           MOVE W-EMIS-MT TO W-SORTIE-MT
           ADD W-ATT-MT TO W-SORTIE-MT
           ADD W-REJ-MT TO W-SORTIE-MT
           IF W-SORTIE-NB = W-ENTREE-NB AND W-SORTIE-MT = W-ENTREE-MT
              DISPLAY 'VIRBCL;BOUCLAGE;OK'
           ELSE
              DISPLAY 'VIRBCL;BOUCLAGE;KO'
              MOVE 16 TO W-RC
           END-IF.
