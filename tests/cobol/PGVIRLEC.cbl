       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRLEC.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - PILOTE DE LECTURE DU FICHIER VIRTRN
      * LIT LE FICHIER DESIGNE PAR LE DD VIRTRN (VARIABLE D'ENVIRONNE-
      * MENT DD_VIRTRN SOUS GNUCOBOL) AVEC LE COPYBOOK GENERE, ET ECRIT
      * PAR ENREGISTREMENT : SEQ;E2E-ID;MONTANT;IBAN BENEF.;
      * VILLE BENEF.;DERNIERE LIGNE D'ADRESSE DU BENEFICIAIRE
      * (DERNIERE ZONE).
      * PROUVE QUE PYTHON ET COBOL LISENT LES MEMES POSITIONS.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-VIRTRN ASSIGN TO VIRTRN
                  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS LE-STATUT.
       DATA DIVISION.
       FILE SECTION.
       FD  F-VIRTRN
           RECORDING MODE IS F
           RECORD CONTAINS 2000 CHARACTERS.
           COPY CPVIRTRN.
       WORKING-STORAGE SECTION.
       01  LE-STATUT                PIC X(2).
           88 LE-OK                 VALUE '00'.
           88 LE-FIN                VALUE '10'.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT F-VIRTRN
           IF NOT LE-OK
              DISPLAY 'PGVIRLEC - OUVERTURE VIRTRN, STATUT ' LE-STATUT
              MOVE 12 TO RETURN-CODE
              GOBACK
           END-IF
           READ F-VIRTRN
           PERFORM UNTIL NOT LE-OK
              DISPLAY TRN-SEQ ';' TRN-E2E-ID ';' TRN-AMOUNT ';'
                      TRN-CDTR-IBAN ';' TRN-CDTR-TOWN ';'
                      TRN-CDTR-ADR-LINE-2
              READ F-VIRTRN
           END-PERFORM
           IF NOT LE-FIN
              DISPLAY 'PGVIRLEC - LECTURE VIRTRN, STATUT ' LE-STATUT
              MOVE 12 TO RETURN-CODE
           END-IF
           CLOSE F-VIRTRN
           GOBACK.
