       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRPIL.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - PILOTE DE TEST DES MODULES DE CONTROLE
      * LIT SUR L'ENTREE STANDARD (SYSIN) UNE DEMANDE PAR LIGNE,
      * JUSQU'A LA LIGNE '*FIN*' :
      *   IBAN;<IBAN>                    -> SPVIRIBA (RG-07, RG-08)
      *   BIC ;<BIC>                     -> SPVIRBIC  (RG-10)
      *   MNT ;<MONTANT 9(9)V99><INDIC>  -> SPVIRMNT  (RG-06)
      *   CARL;<TEXTE LIBRE>             -> SPVIRCAR  (RG-12)
      *   CARI;<IDENTIFIANT>             -> SPVIRCAR  (RG-12)
      * ECRIT POUR CHAQUE DEMANDE : FONCTION;RC;CODE-ISO;POSITION
      * UTILISE PAR LES TESTS DE PROPRIETES ET LES SCENARIOS GHERKIN.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  PI-LIGNE.
           05 PI-FONCTION           PIC X(4).
           05 FILLER                PIC X(1).
           05 PI-DONNEE             PIC X(195).
       01  PI-FIN                   PIC X(5) VALUE '*FIN*'.
       01  PI-RC                    PIC 9(2).
       01  PI-ISO                   PIC X(4).
       01  PI-POSITION              PIC 9(3).
       COPY CPVIRIBA.
       COPY CPVIRBIC.
       COPY CPVIRMNT.
       COPY CPVIRCAR.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           ACCEPT PI-LIGNE
           PERFORM UNTIL PI-LIGNE (1:5) = PI-FIN
              PERFORM 1000-TRAITER-DEMANDE
              ACCEPT PI-LIGNE
           END-PERFORM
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
              WHEN OTHER
                 MOVE 99     TO PI-RC
                 MOVE '????' TO PI-ISO
           END-EVALUATE
           DISPLAY PI-FONCTION ';' PI-RC ';' PI-ISO ';' PI-POSITION.
