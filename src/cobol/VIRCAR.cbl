       IDENTIFICATION DIVISION.
       PROGRAM-ID. VIRCAR.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - JEU DE CARACTERES LATIN DE L'EPC
      * REGLE   : RG-12
      * SOURCE  : EPC132-08 C2PSP IG 2025, 1.4 CHARACTER SET :
      *           a-z A-Z 0-9 / - ? : ( ) . , ' + ESPACE
      *           POUR LES REFERENCES ET IDENTIFIANTS EN PLUS :
      *           NE COMMENCE NI NE FINIT PAR '/', NE CONTIENT PAS '//'
      *           CODE DE REJET FF01 : CHOIX PROJET (DOSSIER, RG-12)
      * LES BLANCS DE FIN DE ZONE SONT DU REMPLISSAGE ET NE COMPTENT
      * PAS DANS LE CONTENU.
      * PORTABLE ASCII / EBCDIC : LETTRES LISTEES UNE PAR UNE.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SPECIAL-NAMES.
           CLASS VCR-LATIN-EPC IS
                 'A' 'B' 'C' 'D' 'E' 'F' 'G' 'H' 'I'
                 'J' 'K' 'L' 'M' 'N' 'O' 'P' 'Q' 'R'
                 'S' 'T' 'U' 'V' 'W' 'X' 'Y' 'Z'
                 'a' 'b' 'c' 'd' 'e' 'f' 'g' 'h' 'i'
                 'j' 'k' 'l' 'm' 'n' 'o' 'p' 'q' 'r'
                 's' 't' 'u' 'v' 'w' 'x' 'y' 'z'
                 '0' THRU '9'
                 '/' '-' '?' ':' '(' ')' '.' ',' "'" '+' ' '.
       DATA DIVISION.
       LOCAL-STORAGE SECTION.
       01  LS-LONGUEUR              PIC 9(3)  COMP.
       01  LS-POS                   PIC 9(3)  COMP.
       LINKAGE SECTION.
       COPY VIRCARL.
       PROCEDURE DIVISION USING VCR-PARMS.
       0000-PRINCIPAL.
           PERFORM 0100-CONTROLER-TEXTE
           GOBACK.

       0100-CONTROLER-TEXTE.
           MOVE 00     TO VCR-RC
           MOVE 0      TO VCR-POSITION
           MOVE SPACES TO VCR-CODE-ISO
           MOVE SPACES TO VCR-LIBELLE
           IF NOT VCR-LIBRE AND NOT VCR-IDENTIFIANT
              MOVE 24 TO VCR-RC
              MOVE 'TYPE DE TEXTE INCONNU' TO VCR-LIBELLE
           ELSE
              PERFORM 1000-MESURER-LONGUEUR
              PERFORM 2000-CONTROLER-JEU
              IF VCR-OK AND VCR-IDENTIFIANT AND LS-LONGUEUR > 0
                 PERFORM 3000-CONTROLER-BARRES
              END-IF
           END-IF
           IF NOT VCR-OK
              MOVE 'FF01' TO VCR-CODE-ISO
           END-IF.

       1000-MESURER-LONGUEUR.
           MOVE 0 TO LS-LONGUEUR
           PERFORM VARYING LS-POS FROM 140 BY -1
                   UNTIL LS-POS < 1 OR LS-LONGUEUR > 0
              IF VCR-TEXTE (LS-POS:1) NOT = SPACE
                 MOVE LS-POS TO LS-LONGUEUR
              END-IF
           END-PERFORM.

       2000-CONTROLER-JEU.
           PERFORM VARYING LS-POS FROM 1 BY 1
                   UNTIL LS-POS > LS-LONGUEUR OR NOT VCR-OK
              IF VCR-TEXTE (LS-POS:1) IS NOT VCR-LATIN-EPC
                 MOVE 21     TO VCR-RC
                 MOVE LS-POS TO VCR-POSITION
                 MOVE 'CARACTERE HORS DU JEU LATIN EPC'
                   TO VCR-LIBELLE
              END-IF
           END-PERFORM.

       3000-CONTROLER-BARRES.
           EVALUATE TRUE
              WHEN VCR-TEXTE (1:1) = '/'
                 MOVE 22 TO VCR-RC
                 MOVE 1  TO VCR-POSITION
              WHEN VCR-TEXTE (LS-LONGUEUR:1) = '/'
                 MOVE 22 TO VCR-RC
                 MOVE LS-LONGUEUR TO VCR-POSITION
              WHEN OTHER
                 PERFORM VARYING LS-POS FROM 1 BY 1
                         UNTIL LS-POS >= LS-LONGUEUR OR NOT VCR-OK
                    IF VCR-TEXTE (LS-POS:2) = '//'
                       MOVE 23     TO VCR-RC
                       MOVE LS-POS TO VCR-POSITION
                    END-IF
                 END-PERFORM
           END-EVALUATE
           IF VCR-RC = 22
              MOVE 'IDENTIFIANT DEBUTANT OU FINISSANT PAR /'
                TO VCR-LIBELLE
           END-IF
           IF VCR-RC = 23
              MOVE 'IDENTIFIANT CONTENANT //' TO VCR-LIBELLE
           END-IF.
