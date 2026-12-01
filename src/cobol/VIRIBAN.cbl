       IDENTIFICATION DIVISION.
       PROGRAM-ID. VIRIBAN.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - CONTROLE D'UN IBAN
      * REGLES  : RG-07 (IBAN DU BENEFICIAIRE)
      *           RG-08 (IBAN DU DONNEUR D'ORDRE, VOLET FORMAT)
      * SOURCES : ISO 13616 ET REGISTRE IBAN SWIFT (STRUCTURE PAR PAYS)
      *           ISO 7064 MOD 97-10 (CLE)
      *           EPC125-05 SCT RULEBOOK 2025, 4.3.1 ET 5.7 (CONTROLE)
      *           EPC135-18 V6.0 (CODE DE REJET AC01)
      *
      * ENTREE  : VIB-IBAN, FORMAT ELECTRONIQUE CADRE A GAUCHE
      * SORTIE  : VIB-RC, VIB-CODE-ISO, VIB-LIBELLE (COPY VIRIBANL)
      * AUCUN ACCES FICHIER : LE MODULE SE TESTE SEUL.
      *
      * PORTABILITE ASCII / EBCDIC : AUCUNE PLAGE 'A' THRU 'Z' NI
      * FUNCTION ORD. EN EBCDIC LES LETTRES NE SONT PAS CONTIGUES ;
      * LES CLASSES ET LA VALEUR DES LETTRES PASSENT PAR DES LISTES
      * EXPLICITES.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SPECIAL-NAMES.
           CLASS VIB-CHIFFRE  IS '0' THRU '9'
           CLASS VIB-MAJ      IS 'A' 'B' 'C' 'D' 'E' 'F' 'G' 'H' 'I'
                                 'J' 'K' 'L' 'M' 'N' 'O' 'P' 'Q' 'R'
                                 'S' 'T' 'U' 'V' 'W' 'X' 'Y' 'Z'
           CLASS VIB-MIN      IS 'a' 'b' 'c' 'd' 'e' 'f' 'g' 'h' 'i'
                                 'j' 'k' 'l' 'm' 'n' 'o' 'p' 'q' 'r'
                                 's' 't' 'u' 'v' 'w' 'x' 'y' 'z'.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
      *    TABLE DES FORMATS IBAN PAR PAYS (GENEREE, LECTURE SEULE)
       COPY VIRIBTB.
       01  VIB-ALPHABET             PIC X(26)
                                    VALUE 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.
       01  VIB-ALPHABET-MIN         PIC X(26)
                                    VALUE 'abcdefghijklmnopqrstuvwxyz'.
       LOCAL-STORAGE SECTION.
       01  LS-IBAN                  PIC X(34).
       01  LS-LONGUEUR              PIC 9(2)  COMP.
       01  LS-POS                   PIC 9(2)  COMP.
       01  LS-FIN-SEGMENT           PIC 9(2)  COMP.
       01  LS-POS-FORMAT            PIC 9(2)  COMP.
       01  LS-NB-CAR                PIC 9(2)  COMP.
       01  LS-TYPE                  PIC X(1).
       01  LS-FORMAT                PIC X(24).
       01  LS-CAR                   PIC X(1).
       01  LS-CHIFFRE REDEFINES LS-CAR PIC 9(1).
       01  LS-RANG-LETTRE           PIC 9(2)  COMP.
       01  LS-VALEUR                PIC 9(2)  COMP.
       01  LS-RESTE                 PIC 9(4)  COMP.
       01  LS-ESPACE-VU             PIC X(1).
           88 LS-ESPACE-TROUVE      VALUE 'O'.
       LINKAGE SECTION.
       COPY VIRIBANL.
       PROCEDURE DIVISION USING VIB-PARMS.
       0000-PRINCIPAL.
           PERFORM 0100-CONTROLER-IBAN
           GOBACK.

      *----------------------------------------------------------------*
      * ENCHAINEMENT DES CONTROLES : LE PREMIER EN ECHEC ARRETE.
      *----------------------------------------------------------------*
       0100-CONTROLER-IBAN.
           PERFORM 1000-INITIALISER
           PERFORM 2100-MESURER-LONGUEUR
           IF VIB-OK
              PERFORM 2200-RECHERCHER-PAYS
           END-IF
           IF VIB-OK
              PERFORM 2300-CONTROLER-LONGUEUR
           END-IF
           IF VIB-OK
              PERFORM 2400-CONTROLER-CHIFFRES-CLE
           END-IF
           IF VIB-OK
              PERFORM 2500-CONTROLER-STRUCTURE
           END-IF
           IF VIB-OK
              PERFORM 2600-CONTROLER-CLE-MOD97
           END-IF
           IF NOT VIB-OK
              MOVE 'AC01' TO VIB-CODE-ISO
           END-IF.

       1000-INITIALISER.
           MOVE 00     TO VIB-RC
           MOVE SPACES TO VIB-CODE-ISO
           MOVE SPACES TO VIB-LIBELLE
           MOVE VIB-IBAN TO LS-IBAN.

      *----------------------------------------------------------------*
      * LONGUEUR UTILE = POSITION DU DERNIER CARACTERE NON BLANC.
      * UN BLANC AVANT CETTE POSITION EST UN CARACTERE INTERDIT.
      *----------------------------------------------------------------*
       2100-MESURER-LONGUEUR.
           MOVE 0 TO LS-LONGUEUR
           PERFORM VARYING LS-POS FROM 34 BY -1
                   UNTIL LS-POS < 1 OR LS-LONGUEUR > 0
              IF LS-IBAN (LS-POS:1) NOT = SPACE
                 MOVE LS-POS TO LS-LONGUEUR
              END-IF
           END-PERFORM
           IF LS-LONGUEUR = 0
              MOVE 10 TO VIB-RC
              MOVE 'IBAN ABSENT' TO VIB-LIBELLE
           ELSE
              MOVE 'N' TO LS-ESPACE-VU
              PERFORM VARYING LS-POS FROM 1 BY 1
                      UNTIL LS-POS > LS-LONGUEUR
                 IF LS-IBAN (LS-POS:1) = SPACE
                    SET LS-ESPACE-TROUVE TO TRUE
                 END-IF
              END-PERFORM
              IF LS-ESPACE-TROUVE
                 MOVE 16 TO VIB-RC
                 MOVE 'ESPACE DANS L''IBAN' TO VIB-LIBELLE
              END-IF
           END-IF.

       2200-RECHERCHER-PAYS.
           SEARCH ALL VIB-PAYS
              AT END
                 MOVE 11 TO VIB-RC
                 MOVE 'PAYS ABSENT DU REGISTRE IBAN' TO VIB-LIBELLE
              WHEN VIB-PAYS-CODE (VIB-IX) = LS-IBAN (1:2)
                 MOVE VIB-PAYS-BBAN (VIB-IX) TO LS-FORMAT
           END-SEARCH.

       2300-CONTROLER-LONGUEUR.
           IF LS-LONGUEUR NOT = VIB-PAYS-LONGUEUR (VIB-IX)
              MOVE 12 TO VIB-RC
              MOVE 'LONGUEUR NON CONFORME AU PAYS' TO VIB-LIBELLE
           END-IF.

       2400-CONTROLER-CHIFFRES-CLE.
           IF LS-IBAN (3:1) IS NOT VIB-CHIFFRE
              OR LS-IBAN (4:1) IS NOT VIB-CHIFFRE
              MOVE 14 TO VIB-RC
              MOVE 'CHIFFRES DE CONTROLE NON NUMERIQUES'
                TO VIB-LIBELLE
           END-IF.

      *----------------------------------------------------------------*
      * LECTURE DU FORMAT BBAN DU REGISTRE, EX. 5!n5!n11!c2!n :
      * CHAQUE SEGMENT = NOMBRE DE CARACTERES, '!', TYPE (n, a, c).
      *   n = CHIFFRE   a = LETTRE MAJUSCULE   c = LETTRE OU CHIFFRE
      *----------------------------------------------------------------*
       2500-CONTROLER-STRUCTURE.
           MOVE 5 TO LS-POS
           MOVE 1 TO LS-POS-FORMAT
           PERFORM UNTIL LS-POS-FORMAT > 24
                      OR LS-FORMAT (LS-POS-FORMAT:1) = SPACE
                      OR NOT VIB-OK
              PERFORM 2510-LIRE-SEGMENT
              COMPUTE LS-FIN-SEGMENT = LS-POS + LS-NB-CAR - 1
              PERFORM VARYING LS-POS FROM LS-POS BY 1
                      UNTIL LS-POS > LS-FIN-SEGMENT OR NOT VIB-OK
                 PERFORM 2520-CONTROLER-CARACTERE
              END-PERFORM
           END-PERFORM.

       2510-LIRE-SEGMENT.
           MOVE 0 TO LS-NB-CAR
           PERFORM UNTIL LS-FORMAT (LS-POS-FORMAT:1) = '!'
              MOVE LS-FORMAT (LS-POS-FORMAT:1) TO LS-CAR
              MULTIPLY 10 BY LS-NB-CAR
              ADD LS-CHIFFRE TO LS-NB-CAR
              ADD 1 TO LS-POS-FORMAT
           END-PERFORM
           MOVE LS-FORMAT (LS-POS-FORMAT + 1:1) TO LS-TYPE
           ADD 2 TO LS-POS-FORMAT.

       2520-CONTROLER-CARACTERE.
           MOVE LS-IBAN (LS-POS:1) TO LS-CAR
           EVALUATE TRUE
              WHEN LS-TYPE = 'n' AND LS-CAR IS VIB-CHIFFRE
                 CONTINUE
              WHEN LS-TYPE = 'a' AND LS-CAR IS VIB-MAJ
                 CONTINUE
              WHEN LS-TYPE = 'c' AND (LS-CAR IS VIB-CHIFFRE
                                   OR LS-CAR IS VIB-MAJ
                                   OR LS-CAR IS VIB-MIN)
                 CONTINUE
              WHEN OTHER
                 MOVE 13 TO VIB-RC
                 MOVE 'STRUCTURE BBAN NON CONFORME AU PAYS'
                   TO VIB-LIBELLE
           END-EVALUATE.

      *----------------------------------------------------------------*
      * ISO 7064 MOD 97-10 : LES 4 PREMIERS CARACTERES PASSENT EN FIN,
      * CHAQUE LETTRE VAUT 10 (A) A 35 (Z), LE NOMBRE OBTENU MODULO 97
      * DOIT VALOIR 1. CALCUL PAR RESTES SUCCESSIFS, SANS GRAND NOMBRE.
      *----------------------------------------------------------------*
       2600-CONTROLER-CLE-MOD97.
           INSPECT LS-IBAN CONVERTING VIB-ALPHABET-MIN TO VIB-ALPHABET
           MOVE 0 TO LS-RESTE
           PERFORM VARYING LS-POS FROM 5 BY 1
                   UNTIL LS-POS > LS-LONGUEUR
              PERFORM 2610-CUMULER-CARACTERE
           END-PERFORM
           PERFORM VARYING LS-POS FROM 1 BY 1 UNTIL LS-POS > 4
              PERFORM 2610-CUMULER-CARACTERE
           END-PERFORM
           IF LS-RESTE NOT = 1
              MOVE 15 TO VIB-RC
              MOVE 'CLE IBAN INCORRECTE (MOD 97-10)' TO VIB-LIBELLE
           END-IF.

       2610-CUMULER-CARACTERE.
           MOVE LS-IBAN (LS-POS:1) TO LS-CAR
           IF LS-CAR IS VIB-CHIFFRE
              COMPUTE LS-RESTE =
                      FUNCTION MOD (LS-RESTE * 10 + LS-CHIFFRE, 97)
           ELSE
              MOVE 0 TO LS-RANG-LETTRE
              INSPECT VIB-ALPHABET TALLYING LS-RANG-LETTRE
                      FOR CHARACTERS BEFORE INITIAL LS-CAR
              COMPUTE LS-VALEUR = LS-RANG-LETTRE + 10
              COMPUTE LS-RESTE =
                      FUNCTION MOD (LS-RESTE * 100 + LS-VALEUR, 97)
           END-IF.
