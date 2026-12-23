       IDENTIFICATION DIVISION.
       PROGRAM-ID. UTVIRIBA.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - TESTS UNITAIRES DU SOUS-PROGRAMME SPVIRIBA
      * CHAQUE CAS PORTE LE NUMERO DE LA REGLE QU'IL VERIFIE (RG-XX).
      * RETURN-CODE 0 SI TOUS LES CAS PASSENT, 8 SINON.
      * CODE ISO ATTENDU '*' : CODE NON VERIFIE POUR CE CAS.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  UT-CAS-VALEURS.
           05 FILLER PIC X(40) VALUE
              'RG-07 IBAN FR valide (exemple registre)'.
           05 FILLER PIC X(34) VALUE
              'FR1420041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '00    '.
           05 FILLER PIC X(40) VALUE
              'RG-07 IBAN DE valide'.
           05 FILLER PIC X(34) VALUE
              'DE89370400440532013000'.
           05 FILLER PIC X(6) VALUE '00    '.
           05 FILLER PIC X(40) VALUE
              'RG-07 IBAN GB valide, segment 4!a'.
           05 FILLER PIC X(34) VALUE
              'GB29NWBK60161331926819'.
           05 FILLER PIC X(6) VALUE '00    '.
           05 FILLER PIC X(40) VALUE
              'RG-07 cle MOD 97-10 fausse'.
           05 FILLER PIC X(34) VALUE
              'FR1420041010050500013M02607'.
           05 FILLER PIC X(6) VALUE '15AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-08 meme controle, sans etat residuel'.
           05 FILLER PIC X(34) VALUE
              'NL91ABNA0417164300'.
           05 FILLER PIC X(6) VALUE '00    '.
           05 FILLER PIC X(40) VALUE
              'RG-07 IBAN absent'.
           05 FILLER PIC X(34) VALUE SPACES.
           05 FILLER PIC X(6) VALUE '10AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 pays absent du registre'.
           05 FILLER PIC X(34) VALUE
              'XX1234567890123456'.
           05 FILLER PIC X(6) VALUE '11AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 code pays en minuscules'.
           05 FILLER PIC X(34) VALUE
              'fr1420041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '11AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 longueur autre que celle du pays'.
           05 FILLER PIC X(34) VALUE
              'FR1420041010050500013M0260'.
           05 FILLER PIC X(6) VALUE '12AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 lettre dans un segment 5!n'.
           05 FILLER PIC X(34) VALUE
              'FR14A0041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '13AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 chiffre dans un segment 4!a'.
           05 FILLER PIC X(34) VALUE
              'GB29NWB160161331926819'.
           05 FILLER PIC X(6) VALUE '13AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 caractere special dans le BBAN'.
           05 FILLER PIC X(34) VALUE
              'FR1420041010050500013M0260-'.
           05 FILLER PIC X(6) VALUE '13AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 cle de controle non numerique'.
           05 FILLER PIC X(34) VALUE
              'FRAB20041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '14AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 espace a l''interieur de l''IBAN'.
           05 FILLER PIC X(34) VALUE
              'FR14 20041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '16AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 espace en tete de zone'.
           05 FILLER PIC X(34) VALUE
              ' FR1420041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '16AC01'.
           05 FILLER PIC X(40) VALUE
              'RG-07 minuscule admise en segment 11!c'.
           05 FILLER PIC X(34) VALUE
              'FR1420041010050500013m02606'.
           05 FILLER PIC X(6) VALUE '00    '.
           05 FILLER PIC X(40) VALUE
              'RG-07 cle 00 refusee (reste 1 exige)'.
           05 FILLER PIC X(34) VALUE
              'FR0020041010050500013M02606'.
           05 FILLER PIC X(6) VALUE '15AC01'.
       01  UT-CAS-TABLE REDEFINES UT-CAS-VALEURS.
           05 UT-CAS OCCURS 17 TIMES INDEXED BY UT-IX.
              10 UT-NOM             PIC X(40).
              10 UT-IBAN            PIC X(34).
              10 UT-RC-ATTENDU      PIC 9(2).
              10 UT-ISO-ATTENDU     PIC X(4).
       01  UT-COMPTEURS.
           05 UT-NB-OK              PIC 9(4) VALUE 0.
           05 UT-NB-KO              PIC 9(4) VALUE 0.
       01  UT-ECART                 PIC X(1).
       COPY CPVIRIBA.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           DISPLAY 'UTVIRIBA - TESTS UNITAIRES SPVIRIBA'
           PERFORM 1000-EXECUTER-CAS
               VARYING UT-IX FROM 1 BY 1 UNTIL UT-IX > 17
           DISPLAY 'BILAN : ' UT-NB-OK ' REUSSI(S), '
                   UT-NB-KO ' ECHEC(S)'
           IF UT-NB-KO > 0
              MOVE 8 TO RETURN-CODE
           ELSE
              MOVE 0 TO RETURN-CODE
           END-IF
           GOBACK.
       1000-EXECUTER-CAS.
           MOVE UT-IBAN (UT-IX) TO VIB-IBAN
           MOVE 99 TO VIB-RC
           MOVE 'XXXX' TO VIB-CODE-ISO
           CALL 'SPVIRIBA' USING VIB-PARMS
           MOVE 'N' TO UT-ECART
           IF VIB-RC NOT = UT-RC-ATTENDU (UT-IX)
              MOVE 'O' TO UT-ECART
           END-IF
           IF UT-ISO-ATTENDU (UT-IX) NOT = '*'
              AND VIB-CODE-ISO NOT = UT-ISO-ATTENDU (UT-IX)
              MOVE 'O' TO UT-ECART
           END-IF
           IF UT-ECART = 'O'
              ADD 1 TO UT-NB-KO
              DISPLAY 'ECHEC   ' UT-NOM (UT-IX)
              DISPLAY '        attendu RC=' UT-RC-ATTENDU (UT-IX)
                      ' ISO=' UT-ISO-ATTENDU (UT-IX)
                      ' / obtenu RC=' VIB-RC ' ISO=' VIB-CODE-ISO
           ELSE
              ADD 1 TO UT-NB-OK
              DISPLAY 'REUSSI  ' UT-NOM (UT-IX)
           END-IF.
