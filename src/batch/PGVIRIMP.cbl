       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRIMP.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - IMPUTATION DES VIREMENTS (STEP040 DE VIRJ0100)
      *
      * ENTREES : VIRPRM  PARAMETRES DU JOUR
      *           VIRCPT  COMPTES DES DONNEURS D'ORDRE, TRIES PAR IBAN
      *           VIRVAL  VIREMENTS CONTROLES PAR PGVIRCTL
      * SORTIES : VIRCPTN NOUVELLE GENERATION DES COMPTES
      *           VIRHISJ HISTORIQUE DU JOUR (SOLDES AVANT ET APRES)
      *           VIREMI  VIREMENTS EMIS (ENTREE DE STEP070, PACS.008)
      *           VIRREJI REJETS DE L'IMPUTATION
      *
      * REGLES  : RG-08 (COMPTE TENU PAR LA BANQUE), RG-09 (STATUT DU
      *           COMPTE), RG-15 (PROVISION : SOLDE + DECOUVERT).
      * CODE RETOUR : 0 SANS REJET, 4 AVEC REJETS, 12 ERREUR TECHNIQUE.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-PRM  ASSIGN TO VIRPRM  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-PRM.
           SELECT F-CPT  ASSIGN TO VIRCPT  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-CPT.
           SELECT F-VAL  ASSIGN TO VIRVAL  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-VAL.
           SELECT F-CPTN ASSIGN TO VIRCPTN ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-CPTN.
           SELECT F-HISJ ASSIGN TO VIRHISJ ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HISJ.
           SELECT F-EMI  ASSIGN TO VIREMI  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-EMI.
           SELECT F-REJ  ASSIGN TO VIRREJI ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJ.
       DATA DIVISION.
       FILE SECTION.
       FD  F-PRM  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 80 CHARACTERS.
           COPY CPVIRPRM.
       FD  F-CPT  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 150 CHARACTERS.
           COPY CPVIRCPT.
       FD  F-VAL  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
           COPY CPVIRTRN.
       FD  F-CPTN RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 150 CHARACTERS.
       01  CPTN-ENR                 PIC X(150).
       FD  F-HISJ RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
           COPY CPVIRHIS.
       FD  F-EMI  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  EMI-ENR                  PIC X(2000).
       FD  F-REJ  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
           COPY CPVIRREJ.
       WORKING-STORAGE SECTION.
       01  FS-PRM                   PIC X(2).
       01  FS-CPT                   PIC X(2).
       01  FS-VAL                   PIC X(2).
       01  FS-CPTN                  PIC X(2).
       01  FS-HISJ                  PIC X(2).
       01  FS-EMI                   PIC X(2).
       01  FS-REJ                   PIC X(2).
       01  W-RC                     PIC 9(2) VALUE 0.
           88 W-ERREUR-TECHNIQUE    VALUE 12.
       01  W-FICHIER                PIC X(8).
       01  W-STATUT                 PIC X(2).
           88 W-STATUT-OK           VALUE '00'.
           88 W-STATUT-FIN          VALUE '10'.
       01  W-DATE-TRT               PIC 9(8).
       01  W-CODE                   PIC X(4).
       01  W-REGLE                  PIC X(5).
       01  W-SOLDE-AVANT            PIC S9(13)V9(2).
      *    UN CHIFFRE DE PLUS QUE LE SOLDE : SOLDE + DECOUVERT Y TIENT
       01  W-DISPONIBLE             PIC S9(14)V9(2).
      *    COMPTES EN TABLE, CLE CROISSANTE CONTROLEE AU CHARGEMENT
       01  W-NB-CPT                 PIC 9(5) COMP VALUE 0.
       01  W-COMPTES.
           05 W-CPT OCCURS 1 TO 20000 TIMES DEPENDING ON W-NB-CPT
                 ASCENDING KEY IS W-CPT-IBAN INDEXED BY IX-CPT.
              10 W-CPT-IBAN         PIC X(34).
              10 W-CPT-STATUT       PIC X(1).
              10 W-CPT-SOLDE        PIC S9(13)V9(2)
                                    SIGN LEADING SEPARATE.
              10 W-CPT-DECOUVERT    PIC 9(13)V9(2).
              10 W-CPT-TITULAIRE    PIC X(70).
              10 FILLER             PIC X(14).
       01  W-COMPTEURS.
           05 W-NB-LUS              PIC 9(7) VALUE 0.
           05 W-NB-EMIS             PIC 9(7) VALUE 0.
           05 W-NB-REJ              PIC 9(7) VALUE 0.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           PERFORM 1000-INITIALISER
           IF NOT W-ERREUR-TECHNIQUE
              PERFORM 2000-IMPUTER-VIREMENTS
           END-IF
           PERFORM 8000-TERMINER
           MOVE W-RC TO RETURN-CODE
           GOBACK.

       1000-INITIALISER.
           OPEN INPUT  F-PRM F-CPT F-VAL
                OUTPUT F-CPTN F-HISJ F-EMI F-REJ
           IF FS-PRM NOT = '00' OR FS-CPT NOT = '00'
              OR FS-VAL NOT = '00' OR FS-CPTN NOT = '00'
              OR FS-HISJ NOT = '00' OR FS-EMI NOT = '00'
              OR FS-REJ NOT = '00'
              DISPLAY 'PGVIRIMP - ERREUR A L''OUVERTURE DES FICHIERS'
              MOVE 12 TO W-RC
           ELSE
              READ F-PRM
              IF FS-PRM NOT = '00'
                 DISPLAY 'PGVIRIMP - VIRPRM ABSENT OU ILLISIBLE '
                         FS-PRM
                 MOVE 12 TO W-RC
              ELSE
                 IF PRM-DATE-TRT IS NOT NUMERIC
                    MOVE 'VIRPRM' TO W-FICHIER
                    PERFORM 9300-DONNEE-INVALIDE
                 ELSE
                    MOVE PRM-DATE-TRT TO W-DATE-TRT
                    PERFORM 1100-CHARGER-COMPTES
                 END-IF
              END-IF
           END-IF.

       1100-CHARGER-COMPTES.
           READ F-CPT
           PERFORM UNTIL FS-CPT NOT = '00' OR W-ERREUR-TECHNIQUE
              EVALUATE TRUE
                 WHEN W-NB-CPT >= 20000
                    DISPLAY 'PGVIRIMP - TABLE DES COMPTES PLEINE'
                    MOVE 12 TO W-RC
                 WHEN W-NB-CPT > 0
                      AND CPT-IBAN NOT > W-CPT-IBAN (W-NB-CPT)
                    DISPLAY 'PGVIRIMP - COMPTES NON TRIES ' CPT-IBAN
                    MOVE 12 TO W-RC
                 WHEN CPT-SOLDE IS NOT NUMERIC
                   OR CPT-DECOUVERT IS NOT NUMERIC
                   OR (CPT-STATUT NOT = 'O' AND NOT = 'C'
                                            AND NOT = 'B')
                    DISPLAY 'PGVIRIMP - COMPTE ILLISIBLE ' CPT-IBAN
                    MOVE 'VIRCPT' TO W-FICHIER
                    PERFORM 9300-DONNEE-INVALIDE
                 WHEN OTHER
                    ADD 1 TO W-NB-CPT
                    MOVE VIRCPT-ENR TO W-CPT (W-NB-CPT)
              END-EVALUATE
              READ F-CPT
           END-PERFORM
           MOVE 'VIRCPT' TO W-FICHIER
           MOVE FS-CPT TO W-STATUT
           PERFORM 9000-VERIFIER-FIN.

       2000-IMPUTER-VIREMENTS.
           READ F-VAL
           PERFORM UNTIL FS-VAL NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-NB-LUS
              IF TRN-AMOUNT IS NUMERIC AND TRN-AMOUNT > 0
                 PERFORM 3000-IMPUTER-UN-VIREMENT
              ELSE
                 MOVE 'VIRVAL' TO W-FICHIER
                 PERFORM 9300-DONNEE-INVALIDE
              END-IF
              READ F-VAL
           END-PERFORM
           MOVE 'VIRVAL' TO W-FICHIER
           MOVE FS-VAL TO W-STATUT
           PERFORM 9000-VERIFIER-FIN.

       3000-IMPUTER-UN-VIREMENT.
           MOVE SPACES TO W-CODE W-REGLE
           IF W-NB-CPT = 0
              MOVE 'AC01'  TO W-CODE
              MOVE 'RG-08' TO W-REGLE
           ELSE
              SEARCH ALL W-CPT
                 AT END
                    MOVE 'AC01'  TO W-CODE
                    MOVE 'RG-08' TO W-REGLE
                 WHEN W-CPT-IBAN (IX-CPT) = TRN-DBTR-IBAN
                    PERFORM 3100-CONTROLER-COMPTE
              END-SEARCH
           END-IF
           IF W-CODE = SPACES
              PERFORM 4000-DEBITER
           ELSE
              PERFORM 6000-REJETER
           END-IF.

      *    RG-09 : COMPTE CLOS AC04, COMPTE BLOQUE AC06
      *    RG-15 : PROVISION INSUFFISANTE AM04
       3100-CONTROLER-COMPTE.
           EVALUATE W-CPT-STATUT (IX-CPT)
              WHEN 'O'
                 COMPUTE W-DISPONIBLE = W-CPT-SOLDE (IX-CPT)
                                      + W-CPT-DECOUVERT (IX-CPT)
                 IF W-DISPONIBLE < TRN-AMOUNT
                    MOVE 'AM04'  TO W-CODE
                    MOVE 'RG-15' TO W-REGLE
                 END-IF
              WHEN 'C'
                 MOVE 'AC04'  TO W-CODE
                 MOVE 'RG-09' TO W-REGLE
              WHEN 'B'
                 MOVE 'AC06'  TO W-CODE
                 MOVE 'RG-09' TO W-REGLE
              WHEN OTHER
                 DISPLAY 'PGVIRIMP - STATUT INCONNU '
                         W-CPT-IBAN (IX-CPT)
                 MOVE 12 TO W-RC
           END-EVALUATE.

       4000-DEBITER.
           IF NOT W-ERREUR-TECHNIQUE
              MOVE W-CPT-SOLDE (IX-CPT) TO W-SOLDE-AVANT
              SUBTRACT TRN-AMOUNT FROM W-CPT-SOLDE (IX-CPT)
                 ON SIZE ERROR
                    MOVE 'VIRCPT' TO W-FICHIER
                    PERFORM 9300-DONNEE-INVALIDE
              END-SUBTRACT
              MOVE SPACES               TO VIRHIS-ENR
              MOVE W-DATE-TRT           TO HIS-DATE-TRT
              MOVE TRN-MSG-ID           TO HIS-MSG-ID
              MOVE TRN-E2E-ID           TO HIS-E2E-ID
              MOVE TRN-DBTR-IBAN        TO HIS-DBTR-IBAN
              MOVE TRN-CDTR-IBAN        TO HIS-CDTR-IBAN
              MOVE TRN-AMOUNT           TO HIS-MONTANT
              MOVE W-SOLDE-AVANT        TO HIS-SOLDE-AVANT
              MOVE W-CPT-SOLDE (IX-CPT) TO HIS-SOLDE-APRES
              MOVE TRN-DATE-EXEC        TO HIS-DATE-EXEC
              WRITE VIRHIS-ENR
              MOVE 'VIRHISJ' TO W-FICHIER
              MOVE FS-HISJ TO W-STATUT
              PERFORM 9100-VERIFIER-ECRITURE
              WRITE EMI-ENR FROM VIRTRN-ENR
              MOVE 'VIREMI' TO W-FICHIER
              MOVE FS-EMI TO W-STATUT
              PERFORM 9100-VERIFIER-ECRITURE
              ADD 1 TO W-NB-EMIS
           END-IF.

       6000-REJETER.
           IF NOT W-ERREUR-TECHNIQUE
              MOVE SPACES        TO VIRREJ-ENR
              MOVE TRN-MSG-ID    TO REJ-MSG-ID
              MOVE TRN-PMTINF-ID TO REJ-PMTINF-ID
              MOVE TRN-SEQ       TO REJ-SEQ
              MOVE TRN-E2E-ID    TO REJ-E2E-ID
              MOVE 'T'           TO REJ-NIVEAU
              MOVE W-CODE        TO REJ-CODE-ISO
              MOVE W-REGLE       TO REJ-REGLE
              MOVE TRN-AMOUNT    TO REJ-MONTANT
              MOVE 1             TO REJ-NB-TX
              MOVE TRN-ORIGINE   TO REJ-ORIGINE
              MOVE TRN-DBTR-IBAN TO REJ-DBTR-IBAN
              MOVE TRN-MSG-ID-BORDS    TO REJ-MSG-ID-BORDS
              MOVE TRN-PMTINF-ID-BORDS TO REJ-PMTINF-ID-BORDS
              MOVE TRN-E2E-ID-BORDS    TO REJ-E2E-ID-BORDS
              WRITE VIRREJ-ENR
              MOVE 'VIRREJI' TO W-FICHIER
              MOVE FS-REJ TO W-STATUT
              PERFORM 9100-VERIFIER-ECRITURE
              ADD 1 TO W-NB-REJ
              IF W-RC < 4
                 MOVE 4 TO W-RC
              END-IF
           END-IF.

       8000-TERMINER.
           IF NOT W-ERREUR-TECHNIQUE
              PERFORM VARYING IX-CPT FROM 1 BY 1
                      UNTIL IX-CPT > W-NB-CPT OR W-ERREUR-TECHNIQUE
                 WRITE CPTN-ENR FROM W-CPT (IX-CPT)
                 MOVE 'VIRCPTN' TO W-FICHIER
                 MOVE FS-CPTN TO W-STATUT
                 PERFORM 9100-VERIFIER-ECRITURE
              END-PERFORM
           END-IF
           DISPLAY 'PGVIRIMP;LUS;' W-NB-LUS
           DISPLAY 'PGVIRIMP;EMIS;' W-NB-EMIS
           DISPLAY 'PGVIRIMP;REJETS;' W-NB-REJ
           CLOSE F-PRM F-CPT F-VAL F-CPTN F-HISJ F-EMI F-REJ
           MOVE 'VIRCPTN' TO W-FICHIER
           MOVE FS-CPTN TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIRHISJ' TO W-FICHIER
           MOVE FS-HISJ TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIREMI' TO W-FICHIER
           MOVE FS-EMI TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIRREJI' TO W-FICHIER
           MOVE FS-REJ TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE.

      *----------------------------------------------------------------*
      * CONTROLE DES ENTREES-SORTIES. SEUL LE STATUT 10 TERMINE UNE
      * LECTURE, SEUL LE STATUT 00 VALIDE UNE ECRITURE : TOUT AUTRE
      * STATUT REND 12 ET LA CHAINE S'ARRETE SANS RIEN VALIDER.
      *----------------------------------------------------------------*
       9000-VERIFIER-FIN.
           IF NOT W-STATUT-FIN AND NOT W-ERREUR-TECHNIQUE
              DISPLAY 'PGVIRIMP - ERREUR DE LECTURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9100-VERIFIER-ECRITURE.
           IF NOT W-STATUT-OK
              DISPLAY 'PGVIRIMP - ERREUR D''ECRITURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9200-VERIFIER-FERMETURE.
           IF NOT W-STATUT-OK AND NOT W-ERREUR-TECHNIQUE
              DISPLAY 'PGVIRIMP - ERREUR DE FERMETURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9300-DONNEE-INVALIDE.
           DISPLAY 'PGVIRIMP - DONNEE INVALIDE DANS ' W-FICHIER
           SET W-ERREUR-TECHNIQUE TO TRUE.
