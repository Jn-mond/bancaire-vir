       IDENTIFICATION DIVISION.
       PROGRAM-ID. UTVIRBIC.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - TESTS UNITAIRES DU SOUS-PROGRAMME SPVIRBIC
      * CONTROLE DU FORMAT BIC (ISO 9362)
      * CHAQUE CAS PORTE LE NUMERO DE LA REGLE QU'IL VERIFIE (RG-10).
      * RETURN-CODE 0 SI TOUS LES CAS PASSENT, 8 SINON.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  UT-CAS-VALEURS.
           05 FILLER PIC X(40) VALUE 'RG-10 BIC absent : accepte'.
           05 FILLER PIC X(11) VALUE SPACES.
           05 FILLER PIC X(1) VALUE 'N'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-10 BIC de 8 caracteres'.
           05 FILLER PIC X(11) VALUE 'BNPAFRPP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-10 BIC de 11 caracteres'.
           05 FILLER PIC X(11) VALUE 'BNPAFRPPXXX'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-10 BIC de test (localisation x0)'.
           05 FILLER PIC X(11) VALUE 'TRNVFRP0'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-10 prefixe alphanumerique (2014)'.
           05 FILLER PIC X(11) VALUE '1234FRPP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-10 longueur 9'.
           05 FILLER PIC X(11) VALUE 'BNPAFRPPX'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '41'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 longueur 7'.
           05 FILLER PIC X(11) VALUE 'BNPAFRP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '41'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 code pays non alphabetique'.
           05 FILLER PIC X(11) VALUE 'BNPA12PP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '42'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 minuscules refusees'.
           05 FILLER PIC X(11) VALUE 'bnpafrpp'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '42'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 espace interne'.
           05 FILLER PIC X(11) VALUE 'BNPA FRPP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '42'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 caractere special'.
           05 FILLER PIC X(11) VALUE 'BNPAFR-P'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '42'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 espace en tete'.
           05 FILLER PIC X(11) VALUE ' BNPAFRPP'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '42'.
           05 FILLER PIC X(4) VALUE 'RC01'.
           05 FILLER PIC X(40) VALUE 'RG-10 BIC valide apres un rejet'.
           05 FILLER PIC X(11) VALUE 'SOGEFRPPXXX'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
       01  UT-CAS-TABLE REDEFINES UT-CAS-VALEURS.
           05 UT-CAS OCCURS 13 TIMES INDEXED BY UT-IX.
              10 UT-NOM             PIC X(40).
              10 UT-BIC             PIC X(11).
              10 UT-PRESENT         PIC X(1).
              10 UT-RC              PIC 9(2).
              10 UT-ISO             PIC X(4).
       01  UT-COMPTEURS.
           05 UT-NB-OK              PIC 9(4) VALUE 0.
           05 UT-NB-KO              PIC 9(4) VALUE 0.
       01  UT-ECART                 PIC X(1).
       COPY CPVIRBIC.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           DISPLAY 'UTVIRBIC - TESTS UNITAIRES SPVIRBIC'
           PERFORM 1000-EXECUTER-CAS
               VARYING UT-IX FROM 1 BY 1 UNTIL UT-IX > 13
           DISPLAY 'BILAN : ' UT-NB-OK ' REUSSI(S), '
                   UT-NB-KO ' ECHEC(S)'
           IF UT-NB-KO > 0
              MOVE 8 TO RETURN-CODE
           ELSE
              MOVE 0 TO RETURN-CODE
           END-IF
           GOBACK.
       1000-EXECUTER-CAS.
           MOVE UT-BIC (UT-IX) TO VBC-BIC
           MOVE SPACE          TO VBC-PRESENT
           MOVE 99             TO VBC-RC
           MOVE 'XXXX'         TO VBC-CODE-ISO
           CALL 'SPVIRBIC' USING VBC-PARMS
           MOVE 'N' TO UT-ECART
           IF VBC-RC NOT = UT-RC (UT-IX)
              OR VBC-CODE-ISO NOT = UT-ISO (UT-IX)
              OR VBC-PRESENT NOT = UT-PRESENT (UT-IX)
              MOVE 'O' TO UT-ECART
           END-IF
           IF UT-ECART = 'O'
              ADD 1 TO UT-NB-KO
              DISPLAY 'ECHEC   ' UT-NOM (UT-IX)
              DISPLAY '        attendu RC=' UT-RC (UT-IX)
                      ' ISO=' UT-ISO (UT-IX)
                      ' PRESENT=' UT-PRESENT (UT-IX)
                      ' / obtenu RC=' VBC-RC ' ISO=' VBC-CODE-ISO
                      ' PRESENT=' VBC-PRESENT
           ELSE
              ADD 1 TO UT-NB-OK
              DISPLAY 'REUSSI  ' UT-NOM (UT-IX)
           END-IF.
