       IDENTIFICATION DIVISION.
       PROGRAM-ID. UTVIRDAT.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - TESTS UNITAIRES DU SOUS-PROGRAMME SPVIRDAT
      * CONTROLE D'UNE DATE ET NUMERO DE JOUR
      * CHAQUE CAS PORTE LE NUMERO DE LA REGLE QU'IL SERT (RG-16).
      * RETURN-CODE 0 SI TOUS LES CAS PASSENT, 8 SINON.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  UT-CAS-VALEURS.
           05 FILLER PIC X(40) VALUE
              'RG-16 premier jour admis'.
           05 FILLER PIC X(8) VALUE '16010101'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000000001'.
           05 FILLER PIC X(40) VALUE
              'RG-16 jour courant'.
           05 FILLER PIC X(8) VALUE '20261202'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000155564'.
           05 FILLER PIC X(40) VALUE
              'RG-16 dernier jour admis'.
           05 FILLER PIC X(8) VALUE '99991231'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '003067671'.
           05 FILLER PIC X(40) VALUE
              'RG-16 29 fevrier, annee bissextile'.
           05 FILLER PIC X(8) VALUE '20240229'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000154557'.
           05 FILLER PIC X(40) VALUE
              'RG-16 29 fevrier 2000, bissextile'.
           05 FILLER PIC X(8) VALUE '20000229'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000145791'.
           05 FILLER PIC X(40) VALUE
              'RG-16 29 fevrier 2100, non bissextile'.
           05 FILLER PIC X(8) VALUE '21000229'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 29 fevrier 2026, non bissextile'.
           05 FILLER PIC X(8) VALUE '20260229'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 30 fevrier, annee bissextile'.
           05 FILLER PIC X(8) VALUE '20240230'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 31 avril'.
           05 FILLER PIC X(8) VALUE '20260431'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 30 avril'.
           05 FILLER PIC X(8) VALUE '20260430'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000155348'.
           05 FILLER PIC X(40) VALUE
              'RG-16 32 janvier'.
           05 FILLER PIC X(8) VALUE '20260132'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 jour zero'.
           05 FILLER PIC X(8) VALUE '20260100'.
           05 FILLER PIC X(2) VALUE '54'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 mois zero'.
           05 FILLER PIC X(8) VALUE '20260015'.
           05 FILLER PIC X(2) VALUE '53'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 mois 13'.
           05 FILLER PIC X(8) VALUE '20261315'.
           05 FILLER PIC X(2) VALUE '53'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 annee 1600'.
           05 FILLER PIC X(8) VALUE '16001231'.
           05 FILLER PIC X(2) VALUE '52'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 date a zero'.
           05 FILLER PIC X(8) VALUE '00000000'.
           05 FILLER PIC X(2) VALUE '52'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 zone a blanc'.
           05 FILLER PIC X(8) VALUE SPACES.
           05 FILLER PIC X(2) VALUE '51'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 zone non numerique'.
           05 FILLER PIC X(8) VALUE '2026AB01'.
           05 FILLER PIC X(2) VALUE '51'.
           05 FILLER PIC X(9) VALUE '000000000'.
           05 FILLER PIC X(40) VALUE
              'RG-16 date valide apres un refus'.
           05 FILLER PIC X(8) VALUE '20261231'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(9) VALUE '000155593'.
       01  UT-CAS-TABLE REDEFINES UT-CAS-VALEURS.
           05 UT-CAS OCCURS 19 TIMES INDEXED BY UT-IX.
              10 UT-NOM             PIC X(40).
              10 UT-DATE            PIC X(8).
              10 UT-RC              PIC 9(2).
              10 UT-JOUR            PIC 9(9).
       01  UT-COMPTEURS.
           05 UT-NB-OK              PIC 9(4) VALUE 0.
           05 UT-NB-KO              PIC 9(4) VALUE 0.
       01  UT-JOUR-OBTENU           PIC 9(9).
       COPY CPVIRDAT.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           DISPLAY 'UTVIRDAT - TESTS UNITAIRES SPVIRDAT'
           PERFORM 1000-EXECUTER-CAS
               VARYING UT-IX FROM 1 BY 1 UNTIL UT-IX > 19
           DISPLAY 'BILAN : ' UT-NB-OK ' REUSSI(S), '
                   UT-NB-KO ' ECHEC(S)'
           IF UT-NB-KO > 0
              MOVE 8 TO RETURN-CODE
           ELSE
              MOVE 0 TO RETURN-CODE
           END-IF
           GOBACK.
       1000-EXECUTER-CAS.
           MOVE UT-DATE (UT-IX) TO VDT-DATE
           MOVE 99              TO VDT-RC
           MOVE 999             TO VDT-JOUR
           CALL 'SPVIRDAT' USING VDT-PARMS
           MOVE VDT-JOUR TO UT-JOUR-OBTENU
           IF VDT-RC NOT = UT-RC (UT-IX)
              OR UT-JOUR-OBTENU NOT = UT-JOUR (UT-IX)
              ADD 1 TO UT-NB-KO
              DISPLAY 'ECHEC   ' UT-NOM (UT-IX)
              DISPLAY '        attendu RC=' UT-RC (UT-IX)
                      ' JOUR=' UT-JOUR (UT-IX)
                      ' / obtenu RC=' VDT-RC ' JOUR=' UT-JOUR-OBTENU
           ELSE
              ADD 1 TO UT-NB-OK
              DISPLAY 'REUSSI  ' UT-NOM (UT-IX)
           END-IF.
