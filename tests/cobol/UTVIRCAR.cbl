       IDENTIFICATION DIVISION.
       PROGRAM-ID. UTVIRCAR.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - TESTS UNITAIRES DU SOUS-PROGRAMME SPVIRCAR
      * JEU DE CARACTERES LATIN EPC
      * CHAQUE CAS PORTE LE NUMERO DE LA REGLE QU'IL VERIFIE (RG-12).
      * RETURN-CODE 0 SI TOUS LES CAS PASSENT, 8 SINON.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  UT-CAS-VALEURS.
           05 FILLER PIC X(40) VALUE 'RG-12 texte libre conforme'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE
              'FACTURE 2026-118 (SOLDE) : MERCI.'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-12 apostrophe, virgule, plus admis'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE 'L''ATELIER+CIE, LYON?'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-12 minuscules admises'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE 'Loyer decembre 2026'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-12 esperluette refusee'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE 'DUPONT & FILS'.
           05 FILLER PIC X(2) VALUE '21'.
           05 FILLER PIC X(3) VALUE '008'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-12 arobase refusee'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE 'contact@exemple.fr'.
           05 FILLER PIC X(2) VALUE '21'.
           05 FILLER PIC X(3) VALUE '008'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-12 texte vide conforme'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE SPACES.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-12 texte libre peut finir par /'.
           05 FILLER PIC X(1) VALUE 'L'.
           05 FILLER PIC X(60) VALUE 'REF A/B/'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-12 identifiant conforme'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'VIR-2026-12-000001'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-12 barre simple interne admise'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'VIR/2026/0001'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-12 identifiant commencant par /'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE '/VIR-0001'.
           05 FILLER PIC X(2) VALUE '22'.
           05 FILLER PIC X(3) VALUE '001'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE
              'RG-12 identifiant finissant par /'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'VIR-0001/'.
           05 FILLER PIC X(2) VALUE '22'.
           05 FILLER PIC X(3) VALUE '009'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-12 identifiant contenant //'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'VIR//0001'.
           05 FILLER PIC X(2) VALUE '23'.
           05 FILLER PIC X(3) VALUE '004'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-12 identifiant hors jeu (_)'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'VIR_0001'.
           05 FILLER PIC X(2) VALUE '21'.
           05 FILLER PIC X(3) VALUE '004'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-12 type de texte inconnu'.
           05 FILLER PIC X(1) VALUE 'X'.
           05 FILLER PIC X(60) VALUE 'ABC'.
           05 FILLER PIC X(2) VALUE '24'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE
              'RG-12 texte conforme apres un rejet'.
           05 FILLER PIC X(1) VALUE 'I'.
           05 FILLER PIC X(60) VALUE 'E2E-0001'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(3) VALUE '000'.
           05 FILLER PIC X(4) VALUE SPACES.
       01  UT-CAS-TABLE REDEFINES UT-CAS-VALEURS.
           05 UT-CAS OCCURS 15 TIMES INDEXED BY UT-IX.
              10 UT-NOM             PIC X(40).
              10 UT-TYPE            PIC X(1).
              10 UT-TEXTE           PIC X(60).
              10 UT-RC              PIC 9(2).
              10 UT-POS             PIC X(3).
              10 UT-ISO             PIC X(4).
       01  UT-COMPTEURS.
           05 UT-NB-OK              PIC 9(4) VALUE 0.
           05 UT-NB-KO              PIC 9(4) VALUE 0.
       01  UT-ECART                 PIC X(1).
       COPY CPVIRCAR.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           DISPLAY 'UTVIRCAR - TESTS UNITAIRES SPVIRCAR'
           PERFORM 1000-EXECUTER-CAS
               VARYING UT-IX FROM 1 BY 1 UNTIL UT-IX > 15
           DISPLAY 'BILAN : ' UT-NB-OK ' REUSSI(S), '
                   UT-NB-KO ' ECHEC(S)'
           IF UT-NB-KO > 0
              MOVE 8 TO RETURN-CODE
           ELSE
              MOVE 0 TO RETURN-CODE
           END-IF
           GOBACK.
       1000-EXECUTER-CAS.
           MOVE UT-TYPE (UT-IX)  TO VCR-TYPE
           MOVE UT-TEXTE (UT-IX) TO VCR-TEXTE
           MOVE 99               TO VCR-RC
           MOVE 999              TO VCR-POSITION
           MOVE 'XXXX'           TO VCR-CODE-ISO
           CALL 'SPVIRCAR' USING VCR-PARMS
           MOVE 'N' TO UT-ECART
           IF VCR-RC NOT = UT-RC (UT-IX)
              OR VCR-POSITION NOT = UT-POS (UT-IX)
              OR VCR-CODE-ISO NOT = UT-ISO (UT-IX)
              MOVE 'O' TO UT-ECART
           END-IF
           IF UT-ECART = 'O'
              ADD 1 TO UT-NB-KO
              DISPLAY 'ECHEC   ' UT-NOM (UT-IX)
              DISPLAY '        attendu RC=' UT-RC (UT-IX)
                      ' POS=' UT-POS (UT-IX)
                      ' ISO=' UT-ISO (UT-IX)
                      ' / obtenu RC=' VCR-RC ' POS=' VCR-POSITION
                      ' ISO=' VCR-CODE-ISO
           ELSE
              ADD 1 TO UT-NB-OK
              DISPLAY 'REUSSI  ' UT-NOM (UT-IX)
           END-IF.
