       IDENTIFICATION DIVISION.
       PROGRAM-ID. VIRBIC.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - CONTROLE DU FORMAT D'UN BIC
      * REGLE   : RG-10
      * SOURCES : EPC132-08 C2PSP IG 2025, 1.5.1 (BIC8 OU BIC11)
      *           ISO 9362:2014 ; MOTIF DU SCHEMA ISO 20022
      *           BICFIDEC2014IDENTIFIER :
      *           [A-Z0-9]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?
      *           EPC135-18 V6.0 (CODE DE REJET RC01)
      * LE BIC EST FACULTATIF : ABSENT, IL EST ACCEPTE (VBC-PRESENT N).
      * CONTROLE DE FORMAT SEULEMENT : L'EXISTENCE DU BIC DANS UN
      * ANNUAIRE N'EST PAS VERIFIEE ICI.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SPECIAL-NAMES.
           CLASS VBC-MAJ      IS 'A' 'B' 'C' 'D' 'E' 'F' 'G' 'H' 'I'
                                 'J' 'K' 'L' 'M' 'N' 'O' 'P' 'Q' 'R'
                                 'S' 'T' 'U' 'V' 'W' 'X' 'Y' 'Z'
           CLASS VBC-MAJ-CHIF IS 'A' 'B' 'C' 'D' 'E' 'F' 'G' 'H' 'I'
                                 'J' 'K' 'L' 'M' 'N' 'O' 'P' 'Q' 'R'
                                 'S' 'T' 'U' 'V' 'W' 'X' 'Y' 'Z'
                                 '0' THRU '9'.
       DATA DIVISION.
       LOCAL-STORAGE SECTION.
       01  LS-LONGUEUR              PIC 9(2)  COMP.
       01  LS-POS                   PIC 9(2)  COMP.
       01  LS-CAR                   PIC X(1).
       LINKAGE SECTION.
       COPY VIRBICL.
       PROCEDURE DIVISION USING VBC-PARMS.
       0000-PRINCIPAL.
           PERFORM 0100-CONTROLER-BIC
           GOBACK.

       0100-CONTROLER-BIC.
           MOVE 00     TO VBC-RC
           MOVE SPACES TO VBC-CODE-ISO
           MOVE SPACES TO VBC-LIBELLE
           IF VBC-BIC = SPACES
              MOVE 'N' TO VBC-PRESENT
           ELSE
              MOVE 'O' TO VBC-PRESENT
              PERFORM 1000-MESURER-LONGUEUR
              IF VBC-OK
                 PERFORM 2000-CONTROLER-FORMAT
              END-IF
           END-IF
           IF NOT VBC-OK
              MOVE 'RC01' TO VBC-CODE-ISO
           END-IF.

      *    LONGUEUR UTILE ; UN BLANC AVANT LA FIN EST UNE ERREUR
      *    DE FORMAT, CONTROLEE AVANT LA LONGUEUR.
       1000-MESURER-LONGUEUR.
           MOVE 0 TO LS-LONGUEUR
           PERFORM VARYING LS-POS FROM 11 BY -1
                   UNTIL LS-POS < 1 OR LS-LONGUEUR > 0
              IF VBC-BIC (LS-POS:1) NOT = SPACE
                 MOVE LS-POS TO LS-LONGUEUR
              END-IF
           END-PERFORM
           PERFORM VARYING LS-POS FROM 1 BY 1
                   UNTIL LS-POS > LS-LONGUEUR OR NOT VBC-OK
              IF VBC-BIC (LS-POS:1) = SPACE
                 MOVE 42 TO VBC-RC
                 MOVE 'ESPACE DANS LE BIC' TO VBC-LIBELLE
              END-IF
           END-PERFORM
           IF VBC-OK AND LS-LONGUEUR NOT = 8 AND NOT = 11
              MOVE 41 TO VBC-RC
              MOVE 'BIC DE LONGUEUR AUTRE QUE 8 OU 11' TO VBC-LIBELLE
           END-IF.

      *    POSITIONS 1-4 PREFIXE, 5-6 PAYS, 7-8 LOCALISATION,
      *    9-11 AGENCE (BIC11 SEULEMENT)
       2000-CONTROLER-FORMAT.
           PERFORM VARYING LS-POS FROM 1 BY 1
                   UNTIL LS-POS > LS-LONGUEUR OR NOT VBC-OK
              MOVE VBC-BIC (LS-POS:1) TO LS-CAR
              IF LS-POS = 5 OR LS-POS = 6
                 IF LS-CAR IS NOT VBC-MAJ
                    MOVE 42 TO VBC-RC
                 END-IF
              ELSE
                 IF LS-CAR IS NOT VBC-MAJ-CHIF
                    MOVE 42 TO VBC-RC
                 END-IF
              END-IF
           END-PERFORM
           IF NOT VBC-OK
              MOVE 'BIC NON CONFORME A ISO 9362' TO VBC-LIBELLE
           END-IF.
