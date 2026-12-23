       IDENTIFICATION DIVISION.
       PROGRAM-ID. UTVIRMNT.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - TESTS UNITAIRES DU SOUS-PROGRAMME SPVIRMNT
      * CONTROLE DU MONTANT
      * CHAQUE CAS PORTE LE NUMERO DE LA REGLE QU'IL VERIFIE (RG-06).
      * RETURN-CODE 0 SI TOUS LES CAS PASSENT, 8 SINON.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  UT-CAS-VALEURS.
           05 FILLER PIC X(40) VALUE 'RG-06 montant minimal 0,01'.
           05 FILLER PIC X(11) VALUE '00000000001'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE
              'RG-06 montant maximal 999 999 999,99'.
           05 FILLER PIC X(11) VALUE '99999999999'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-06 montant courant 1 250,00'.
           05 FILLER PIC X(11) VALUE '00000125000'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
           05 FILLER PIC X(40) VALUE 'RG-06 montant nul'.
           05 FILLER PIC X(11) VALUE '00000000000'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '31'.
           05 FILLER PIC X(4) VALUE 'AM01'.
           05 FILLER PIC X(40) VALUE
              'RG-06 depassement signale (indic O)'.
           05 FILLER PIC X(11) VALUE '99999999999'.
           05 FILLER PIC X(1) VALUE 'O'.
           05 FILLER PIC X(2) VALUE '32'.
           05 FILLER PIC X(4) VALUE 'AM02'.
           05 FILLER PIC X(40) VALUE
              'RG-06 plus de 2 decimales (indic D)'.
           05 FILLER PIC X(11) VALUE '00000125000'.
           05 FILLER PIC X(1) VALUE 'D'.
           05 FILLER PIC X(2) VALUE '33'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE
              'RG-06 zone non numerique (anti-S0C7)'.
           05 FILLER PIC X(11) VALUE '0000012A000'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '34'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-06 zone montant a blanc'.
           05 FILLER PIC X(11) VALUE SPACES.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '34'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE 'RG-06 indicateur inconnu'.
           05 FILLER PIC X(11) VALUE '00000125000'.
           05 FILLER PIC X(1) VALUE 'X'.
           05 FILLER PIC X(2) VALUE '35'.
           05 FILLER PIC X(4) VALUE 'FF01'.
           05 FILLER PIC X(40) VALUE
              'RG-06 montant valide apres un rejet'.
           05 FILLER PIC X(11) VALUE '00000000150'.
           05 FILLER PIC X(1) VALUE ' '.
           05 FILLER PIC X(2) VALUE '00'.
           05 FILLER PIC X(4) VALUE SPACES.
       01  UT-CAS-TABLE REDEFINES UT-CAS-VALEURS.
           05 UT-CAS OCCURS 10 TIMES INDEXED BY UT-IX.
              10 UT-NOM             PIC X(40).
              10 UT-MONTANT         PIC X(11).
              10 UT-INDIC           PIC X(1).
              10 UT-RC              PIC 9(2).
              10 UT-ISO             PIC X(4).
       01  UT-COMPTEURS.
           05 UT-NB-OK              PIC 9(4) VALUE 0.
           05 UT-NB-KO              PIC 9(4) VALUE 0.
       01  UT-ECART                 PIC X(1).
       COPY CPVIRMNT.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           DISPLAY 'UTVIRMNT - TESTS UNITAIRES SPVIRMNT'
           PERFORM 1000-EXECUTER-CAS
               VARYING UT-IX FROM 1 BY 1 UNTIL UT-IX > 10
           DISPLAY 'BILAN : ' UT-NB-OK ' REUSSI(S), '
                   UT-NB-KO ' ECHEC(S)'
           IF UT-NB-KO > 0
              MOVE 8 TO RETURN-CODE
           ELSE
              MOVE 0 TO RETURN-CODE
           END-IF
           GOBACK.
       1000-EXECUTER-CAS.
           MOVE UT-MONTANT (UT-IX) TO VMT-MONTANT-X
           MOVE UT-INDIC (UT-IX)   TO VMT-INDIC
           MOVE 99                 TO VMT-RC
           MOVE 'XXXX'             TO VMT-CODE-ISO
           CALL 'SPVIRMNT' USING VMT-PARMS
           MOVE 'N' TO UT-ECART
           IF VMT-RC NOT = UT-RC (UT-IX)
              OR VMT-CODE-ISO NOT = UT-ISO (UT-IX)
              MOVE 'O' TO UT-ECART
           END-IF
           IF UT-ECART = 'O'
              ADD 1 TO UT-NB-KO
              DISPLAY 'ECHEC   ' UT-NOM (UT-IX)
              DISPLAY '        attendu RC=' UT-RC (UT-IX)
                      ' ISO=' UT-ISO (UT-IX)
                      ' / obtenu RC=' VMT-RC ' ISO=' VMT-CODE-ISO
           ELSE
              ADD 1 TO UT-NB-OK
              DISPLAY 'REUSSI  ' UT-NOM (UT-IX)
           END-IF.
