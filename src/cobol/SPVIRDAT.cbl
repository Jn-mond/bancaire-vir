       IDENTIFICATION DIVISION.
       PROGRAM-ID. SPVIRDAT.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - CONTROLE D'UNE DATE ET NUMERO DE JOUR
      * REGLES  : SERT RG-02, RG-14, RG-16 (CALCULS SUR LES DATES)
      * SOURCES : ENTERPRISE COBOL 6.4 LANGUAGE REFERENCE,
      *           INTEGER-OF-DATE : ANNEE DE 1601 A 9999, MOIS DE 1 A
      *           12, JOUR VALIDE POUR CE MOIS ET CETTE ANNEE
      *
      * INTEGER-OF-DATE EXIGE UNE DATE REELLE. SUR UNE DATE IMPOSSIBLE
      * SON EFFET DEPEND DU COMPILATEUR (0 AVEC GNUCOBOL, ARRET DU
      * PROGRAMME AVEC VISUAL COBOL) : LA DATE EST DONC CONTROLEE
      * AVANT. VDT-JOUR VAUT 0 SI LA DATE EST REFUSEE.
      *----------------------------------------------------------------*
       DATA DIVISION.
       LOCAL-STORAGE SECTION.
       01  L-DERNIER-JOUR           PIC 9(2).
       LINKAGE SECTION.
       COPY CPVIRDAT.
       PROCEDURE DIVISION USING VDT-PARMS.
       0000-PRINCIPAL.
           SET VDT-OK TO TRUE
           MOVE 0 TO VDT-JOUR
           PERFORM 1000-CONTROLER-DATE
           IF VDT-OK
              COMPUTE VDT-JOUR = FUNCTION INTEGER-OF-DATE (VDT-DATE-N)
           END-IF
           GOBACK.

       1000-CONTROLER-DATE.
           EVALUATE TRUE
              WHEN VDT-DATE-N IS NOT NUMERIC
                 SET VDT-NON-NUMERIQUE TO TRUE
              WHEN VDT-AAAA < 1601
                 SET VDT-ANNEE-KO TO TRUE
              WHEN VDT-MM < 1 OR VDT-MM > 12
                 SET VDT-MOIS-KO TO TRUE
              WHEN OTHER
                 PERFORM 1100-CHERCHER-DERNIER-JOUR
                 IF VDT-JJ < 1 OR VDT-JJ > L-DERNIER-JOUR
                    SET VDT-JOUR-KO TO TRUE
                 END-IF
           END-EVALUATE.

       1100-CHERCHER-DERNIER-JOUR.
           EVALUATE VDT-MM
              WHEN 2
                 PERFORM 1200-DERNIER-JOUR-FEVRIER
              WHEN 4
              WHEN 6
              WHEN 9
              WHEN 11
                 MOVE 30 TO L-DERNIER-JOUR
              WHEN OTHER
                 MOVE 31 TO L-DERNIER-JOUR
           END-EVALUATE.

      *    BISSEXTILE : DIVISIBLE PAR 4, SAUF LES SIECLES NON
      *    DIVISIBLES PAR 400 (CALENDRIER GREGORIEN).
       1200-DERNIER-JOUR-FEVRIER.
           EVALUATE TRUE
              WHEN FUNCTION MOD (VDT-AAAA, 400) = 0
                 MOVE 29 TO L-DERNIER-JOUR
              WHEN FUNCTION MOD (VDT-AAAA, 100) = 0
                 MOVE 28 TO L-DERNIER-JOUR
              WHEN FUNCTION MOD (VDT-AAAA, 4) = 0
                 MOVE 29 TO L-DERNIER-JOUR
              WHEN OTHER
                 MOVE 28 TO L-DERNIER-JOUR
           END-EVALUATE.
