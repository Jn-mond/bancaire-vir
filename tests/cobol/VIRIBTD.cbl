       IDENTIFICATION DIVISION.
       PROGRAM-ID. VIRIBTD.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - PILOTE DE TEST DE VIRIBAN
      * LIT UN IBAN PAR LIGNE SUR L'ENTREE STANDARD (SYSIN) JUSQU'A LA
      * LIGNE '*FIN*', APPELLE VIRIBAN ET ECRIT POUR CHAQUE LIGNE :
      *   RC;CODE-ISO;IBAN
      * UTILISE PAR LES TESTS DE PROPRIETES ET LES SCENARIOS GHERKIN.
      *----------------------------------------------------------------*
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  TD-LIGNE                 PIC X(80).
           88 TD-FIN                VALUE '*FIN*'.
       COPY VIRIBANL.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           ACCEPT TD-LIGNE
           PERFORM UNTIL TD-FIN
              MOVE TD-LIGNE (1:34) TO VIB-IBAN
              CALL 'VIRIBAN' USING VIB-PARMS
              DISPLAY VIB-RC ';' VIB-CODE-ISO ';' VIB-IBAN
              ACCEPT TD-LIGNE
           END-PERFORM
           GOBACK.
