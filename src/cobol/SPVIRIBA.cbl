       IDENTIFICATION DIVISION.
       PROGRAM-ID. SPVIRIBA.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - CONTROLE D'UN IBAN
      * REGLES  : RG-07 (IBAN DU BENEFICIAIRE)
      *           RG-08 (IBAN DU DONNEUR D'ORDRE, VOLET FORMAT)
      * SOURCES : ISO 13616 ET REGISTRE IBAN SWIFT (STRUCTURE PAR PAYS)
      *           ISO 7064 MOD 97-10 (CLE)
      *           EPC125-05 SCT RULEBOOK 2025, 4.3.1 ET 5.7 (CONTROLE)
      *           EPC135-18 V6.1 (CODE DE REJET AC01)
      *
      * ENTREE  : VIB-IBAN, FORMAT ELECTRONIQUE CADRE A GAUCHE
      * SORTIE  : VIB-RC, VIB-CODE-ISO, VIB-LIBELLE (COPY CPVIRIBA)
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
       COPY CPVIRIBT.
       01  VIB-ALPHABET             PIC X(26)
                                    VALUE 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.
       01  VIB-ALPHABET-MIN         PIC X(26)
                                    VALUE 'abcdefghijklmnopqrstuvwxyz'.
       LOCAL-STORAGE SECTION.
       01  L-IBAN                   PIC X(34).
       01  L-LONGUEUR               PIC 9(2)  COMP.
       01  L-POS                    PIC 9(2)  COMP.
       01  L-FIN-SEGMENT            PIC 9(2)  COMP.
       01  L-POS-FORMAT             PIC 9(2)  COMP.
       01  L-NB-CAR                 PIC 9(2)  COMP.
       01  L-TYPE                   PIC X(1).
       01  L-FORMAT                 PIC X(24).
       01  L-CAR                    PIC X(1).
       01  L-CHIFFRE REDEFINES L-CAR PIC 9(1).
       01  L-RANG-LETTRE            PIC 9(2)  COMP.
       01  L-VALEUR                 PIC 9(2)  COMP.
       01  L-RESTE                  PIC 9(4)  COMP.
       01  L-ESPACE-VU              PIC X(1).
           88 L-ESPACE-TROUVE       VALUE 'O'.
           88 L-ESPACE-ABSENT       VALUE 'N'.
       LINKAGE SECTION.
       COPY CPVIRIBA.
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
           SET VIB-OK TO TRUE
           MOVE SPACES TO VIB-CODE-ISO
           MOVE SPACES TO VIB-LIBELLE
           MOVE VIB-IBAN TO L-IBAN.

      *----------------------------------------------------------------*
      * LONGUEUR UTILE = POSITION DU DERNIER CARACTERE NON BLANC.
      * UN BLANC AVANT CETTE POSITION EST UN CARACTERE INTERDIT.
      *----------------------------------------------------------------*
       2100-MESURER-LONGUEUR.
           MOVE 0 TO L-LONGUEUR
           PERFORM VARYING L-POS FROM 34 BY -1
                   UNTIL L-POS < 1 OR L-LONGUEUR > 0
              IF L-IBAN (L-POS:1) NOT = SPACE
                 MOVE L-POS TO L-LONGUEUR
              END-IF
           END-PERFORM
           IF L-LONGUEUR = 0
              SET VIB-VIDE TO TRUE
              MOVE 'IBAN ABSENT' TO VIB-LIBELLE
           ELSE
              SET L-ESPACE-ABSENT TO TRUE
              PERFORM VARYING L-POS FROM 1 BY 1
                      UNTIL L-POS > L-LONGUEUR
                 IF L-IBAN (L-POS:1) = SPACE
                    SET L-ESPACE-TROUVE TO TRUE
                 END-IF
              END-PERFORM
              IF L-ESPACE-TROUVE
                 SET VIB-CAR-INTERDIT TO TRUE
                 MOVE 'ESPACE DANS L''IBAN' TO VIB-LIBELLE
              END-IF
           END-IF.

       2200-RECHERCHER-PAYS.
           SEARCH ALL VIB-PAYS
              AT END
                 SET VIB-PAYS-INCONNU TO TRUE
                 MOVE 'PAYS ABSENT DU REGISTRE IBAN' TO VIB-LIBELLE
              WHEN VIB-PAYS-CODE (VIB-IX) = L-IBAN (1:2)
                 MOVE VIB-PAYS-BBAN (VIB-IX) TO L-FORMAT
           END-SEARCH.

       2300-CONTROLER-LONGUEUR.
           IF L-LONGUEUR NOT = VIB-PAYS-LONGUEUR (VIB-IX)
              SET VIB-LONGUEUR-KO TO TRUE
              MOVE 'LONGUEUR NON CONFORME AU PAYS' TO VIB-LIBELLE
           END-IF.

       2400-CONTROLER-CHIFFRES-CLE.
           IF L-IBAN (3:1) IS NOT VIB-CHIFFRE
              OR L-IBAN (4:1) IS NOT VIB-CHIFFRE
              SET VIB-CONTROLE-NON-NUM TO TRUE
              MOVE 'CHIFFRES DE CONTROLE NON NUMERIQUES'
                TO VIB-LIBELLE
           END-IF.

      *----------------------------------------------------------------*
      * LECTURE DU FORMAT BBAN DU REGISTRE, EX. 5!n5!n11!c2!n :
      * CHAQUE SEGMENT = NOMBRE DE CARACTERES, '!', TYPE (n, a, c).
      *   n = CHIFFRE   a = LETTRE MAJUSCULE   c = LETTRE OU CHIFFRE
      *----------------------------------------------------------------*
       2500-CONTROLER-STRUCTURE.
           MOVE 5 TO L-POS
           MOVE 1 TO L-POS-FORMAT
           PERFORM UNTIL L-POS-FORMAT > 24
                      OR L-FORMAT (L-POS-FORMAT:1) = SPACE
                      OR NOT VIB-OK
              PERFORM 2510-LIRE-SEGMENT
              COMPUTE L-FIN-SEGMENT = L-POS + L-NB-CAR - 1
              PERFORM VARYING L-POS FROM L-POS BY 1
                      UNTIL L-POS > L-FIN-SEGMENT OR NOT VIB-OK
                 PERFORM 2520-CONTROLER-CARACTERE
              END-PERFORM
           END-PERFORM.

       2510-LIRE-SEGMENT.
           MOVE 0 TO L-NB-CAR
           PERFORM UNTIL L-FORMAT (L-POS-FORMAT:1) = '!'
              MOVE L-FORMAT (L-POS-FORMAT:1) TO L-CAR
              MULTIPLY 10 BY L-NB-CAR
              ADD L-CHIFFRE TO L-NB-CAR
              ADD 1 TO L-POS-FORMAT
           END-PERFORM
           MOVE L-FORMAT (L-POS-FORMAT + 1:1) TO L-TYPE
           ADD 2 TO L-POS-FORMAT.

       2520-CONTROLER-CARACTERE.
           MOVE L-IBAN (L-POS:1) TO L-CAR
           EVALUATE TRUE
              WHEN L-TYPE = 'n' AND L-CAR IS VIB-CHIFFRE
                 CONTINUE
              WHEN L-TYPE = 'a' AND L-CAR IS VIB-MAJ
                 CONTINUE
              WHEN L-TYPE = 'c' AND (L-CAR IS VIB-CHIFFRE
                                  OR L-CAR IS VIB-MAJ
                                  OR L-CAR IS VIB-MIN)
                 CONTINUE
              WHEN OTHER
                 SET VIB-STRUCTURE-KO TO TRUE
                 MOVE 'STRUCTURE BBAN NON CONFORME AU PAYS'
                   TO VIB-LIBELLE
           END-EVALUATE.

      *----------------------------------------------------------------*
      * ISO 7064 MOD 97-10 : LES 4 PREMIERS CARACTERES PASSENT EN FIN,
      * CHAQUE LETTRE VAUT 10 (A) A 35 (Z), LE NOMBRE OBTENU MODULO 97
      * DOIT VALOIR 1. CALCUL PAR RESTES SUCCESSIFS, SANS GRAND NOMBRE.
      *----------------------------------------------------------------*
       2600-CONTROLER-CLE-MOD97.
           INSPECT L-IBAN CONVERTING VIB-ALPHABET-MIN TO VIB-ALPHABET
           MOVE 0 TO L-RESTE
           PERFORM VARYING L-POS FROM 5 BY 1
                   UNTIL L-POS > L-LONGUEUR
              PERFORM 2610-CUMULER-CARACTERE
           END-PERFORM
           PERFORM VARYING L-POS FROM 1 BY 1 UNTIL L-POS > 4
              PERFORM 2610-CUMULER-CARACTERE
           END-PERFORM
           IF L-RESTE NOT = 1
              SET VIB-CLE-KO TO TRUE
              MOVE 'CLE IBAN INCORRECTE (MOD 97-10)' TO VIB-LIBELLE
           END-IF.

       2610-CUMULER-CARACTERE.
           MOVE L-IBAN (L-POS:1) TO L-CAR
           IF L-CAR IS VIB-CHIFFRE
              COMPUTE L-RESTE =
                      FUNCTION MOD (L-RESTE * 10 + L-CHIFFRE, 97)
           ELSE
              MOVE 0 TO L-RANG-LETTRE
              INSPECT VIB-ALPHABET TALLYING L-RANG-LETTRE
                      FOR CHARACTERS BEFORE INITIAL L-CAR
              COMPUTE L-VALEUR = L-RANG-LETTRE + 10
              COMPUTE L-RESTE =
                      FUNCTION MOD (L-RESTE * 100 + L-VALEUR, 97)
           END-IF.
