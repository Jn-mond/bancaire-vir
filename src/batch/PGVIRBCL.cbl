       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRBCL.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - BOUCLAGE DE LA CHAINE (STEP050 DU JOB VIRJ0100)
      *
      * RG-20 : TOUT VIREMENT ENTRE DANS LA CHAINE EN RESSORT EMIS,
      * ENTREPOSE OU REJETE, EN NOMBRE COMME EN MONTANT. LES COMPTES ET
      * L'HISTORIQUE DOIVENT RACONTER LA MEME JOURNEE :
      *   - LES VIREMENTS RECUS DU CLIENT SONT TOUS ENTRES DANS LA
      *     CHAINE OU ECARTES PAR L'ADAPTATEUR (ADR 0012) ;
      *   - L'ENTREPOT DE LA VEILLE A ETE RELU EN ENTIER ;
      *   - VIRHISJ PORTE AUTANT DE VIREMENTS QUE VIREMI, MEME TOTAL ;
      *   - AUCUN COMPTE N'APPARAIT NI NE DISPARAIT DE VIRCPT A VIRCPTN;
      *   - LA BAISSE DES SOLDES EGALE LE TOTAL EMIS, AU CENTIME ;
      *   - LA PURGE NE PERD, N'AJOUTE NI NE CHANGE AUCUN VIREMENT :
      *     VIRHIS + VIRHISJ SE RETROUVE DANS VIRHISN ET VIRHISA.
      *
      * ENTREES : VIRRCU  NOMBRE ET TOTAL RECUS DU CLIENT
      *           VIRREJA REJETS DE L'ADAPTATEUR D'ENTREE
      *           VIRATTV ENTREPOT DE LA VEILLE
      *           VIRTRN  VIREMENTS ENTRES (SORTIES D'ENTREPOT + REMISE)
      *           VIREMI  VIREMENTS EMIS
      *           VIRATT  VIREMENTS ENTREPOSES
      *           VIRREJC REJETS DU CONTROLE (UN REJET F COMPTE NB-TX)
      *           VIRREJI REJETS DE L'IMPUTATION
      *           VIRHISJ HISTORIQUE DU JOUR
      *           VIRHIS  HISTORIQUE DE LA VEILLE
      *           VIRHISN HISTORIQUE APRES PURGE
      *           VIRHISA VIREMENTS ARCHIVES PAR LA PURGE
      *           VIRCPT  COMPTES AVANT IMPUTATION
      *           VIRCPTN COMPTES APRES IMPUTATION
      * SORTIE  : COMPTE RENDU SUR SYSOUT, UNE LIGNE PAR TOTAL
      * CODE RETOUR : 0 BOUCLAGE JUSTE, 12 ERREUR TECHNIQUE,
      *               16 BOUCLAGE FAUX (LA CHAINE S'ARRETE).
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-RCU  ASSIGN TO VIRRCU  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-RCU.
           SELECT F-REJA ASSIGN TO VIRREJA ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJA.
           SELECT F-ATTV ASSIGN TO VIRATTV ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-ATTV.
           SELECT F-TRN  ASSIGN TO VIRTRN  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-TRN.
           SELECT F-EMI  ASSIGN TO VIREMI  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-EMI.
           SELECT F-ATT  ASSIGN TO VIRATT  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-ATT.
           SELECT F-REJC ASSIGN TO VIRREJC ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJC.
           SELECT F-REJI ASSIGN TO VIRREJI ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJI.
           SELECT F-HISJ ASSIGN TO VIRHISJ ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HISJ.
           SELECT F-HIS  ASSIGN TO VIRHIS  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HIS.
           SELECT F-HISN ASSIGN TO VIRHISN ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HISN.
           SELECT F-HISA ASSIGN TO VIRHISA ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HISA.
           SELECT F-CPT  ASSIGN TO VIRCPT  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-CPT.
           SELECT F-CPTN ASSIGN TO VIRCPTN ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-CPTN.
       DATA DIVISION.
       FILE SECTION.
       FD  F-RCU  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 100 CHARACTERS.
           COPY CPVIRRCU.
       FD  F-REJA RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  REJA-ENR-F               PIC X(200).
       FD  F-ATTV RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  ATTV-ENR-F               PIC X(2000).
       FD  F-TRN  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  TRN-ENR-F                PIC X(2000).
       FD  F-EMI  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  EMI-ENR-F                PIC X(2000).
       FD  F-ATT  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  ATT-ENR-F                PIC X(2000).
       FD  F-REJC RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  REJC-ENR-F               PIC X(200).
       FD  F-REJI RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  REJI-ENR-F               PIC X(200).
       FD  F-HISJ RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  HISJ-ENR-F               PIC X(200).
       FD  F-HIS  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  HIS-ENR-F                PIC X(200).
       FD  F-HISN RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  HISN-ENR-F               PIC X(200).
       FD  F-HISA RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
       01  HISA-ENR-F               PIC X(200).
       FD  F-CPT  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 150 CHARACTERS.
       01  CPT-ENR-F                PIC X(150).
       FD  F-CPTN RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 150 CHARACTERS.
       01  CPTN-ENR-F               PIC X(150).
       WORKING-STORAGE SECTION.
       01  FS-RCU                   PIC X(2).
       01  FS-REJA                  PIC X(2).
       01  FS-ATTV                  PIC X(2).
       01  FS-TRN                   PIC X(2).
       01  FS-EMI                   PIC X(2).
       01  FS-ATT                   PIC X(2).
       01  FS-REJC                  PIC X(2).
       01  FS-REJI                  PIC X(2).
       01  FS-HISJ                  PIC X(2).
       01  FS-HIS                   PIC X(2).
       01  FS-HISN                  PIC X(2).
       01  FS-HISA                  PIC X(2).
       01  FS-CPT                   PIC X(2).
       01  FS-CPTN                  PIC X(2).
       01  W-RC                     PIC 9(2) VALUE 0.
           88 W-ERREUR-TECHNIQUE    VALUE 12.
           88 W-BOUCLAGE-FAUX       VALUE 16.
       01  W-FICHIER                PIC X(8).
       01  W-STATUT                 PIC X(2).
           88 W-STATUT-OK           VALUE '00'.
           88 W-STATUT-FIN          VALUE '10'.
       COPY CPVIRTRN.
       COPY CPVIRREJ.
       COPY CPVIRCPT.
       COPY CPVIRHIS.
      *    PROCHAIN VIREMENT GARDE ET PROCHAIN VIREMENT ARCHIVE
       01  W-HISN-LU                PIC X(200).
       01  W-HISA-LU                PIC X(200).
       01  W-PURGE-CONFORME         PIC X(1) VALUE 'O'.
           88 W-PURGE-OK            VALUE 'O'.
           88 W-PURGE-KO            VALUE 'N'.
       01  W-RECEPTION-CONFORME     PIC X(1) VALUE 'O'.
           88 W-RECEPTION-OK        VALUE 'O'.
           88 W-RECEPTION-KO        VALUE 'N'.
       01  W-TOTAUX.
           05 W-RECU-NB             PIC 9(7)       VALUE 0.
           05 W-RECU-MT             PIC 9(13)V9(2) VALUE 0.
           05 W-ECART-NB            PIC 9(7)       VALUE 0.
           05 W-ECART-MT            PIC 9(13)V9(2) VALUE 0.
           05 W-VEILLE-NB           PIC 9(7)       VALUE 0.
           05 W-VEILLE-MT           PIC 9(13)V9(2) VALUE 0.
           05 W-RELU-NB             PIC 9(7)       VALUE 0.
           05 W-RELU-MT             PIC 9(13)V9(2) VALUE 0.
           05 W-ENTREE-NB           PIC 9(7)       VALUE 0.
           05 W-ENTREE-MT           PIC 9(13)V9(2) VALUE 0.
           05 W-EMIS-NB             PIC 9(7)       VALUE 0.
           05 W-EMIS-MT             PIC 9(13)V9(2) VALUE 0.
           05 W-ATT-NB              PIC 9(7)       VALUE 0.
           05 W-ATT-MT              PIC 9(13)V9(2) VALUE 0.
           05 W-REJ-NB              PIC 9(7)       VALUE 0.
           05 W-REJ-MT              PIC 9(13)V9(2) VALUE 0.
           05 W-SORTIE-NB           PIC 9(7)       VALUE 0.
           05 W-SORTIE-MT           PIC 9(13)V9(2) VALUE 0.
           05 W-HISJ-NB             PIC 9(7)       VALUE 0.
           05 W-HISJ-MT             PIC 9(13)V9(2) VALUE 0.
           05 W-ARC-NB              PIC 9(7)       VALUE 0.
           05 W-ARC-MT              PIC 9(13)V9(2) VALUE 0.
           05 W-CPT-NB              PIC 9(7)       VALUE 0.
           05 W-DEBIT-MT            PIC S9(13)V9(2) VALUE 0.
       01  W-COMPTES-CONFORMES      PIC X(1) VALUE 'O'.
           88 W-COMPTES-OK          VALUE 'O'.
           88 W-COMPTES-KO          VALUE 'N'.
       01  W-IBAN-AVANT             PIC X(34).
       01  W-SOLDE-AVANT            PIC S9(13)V9(2).
       01  W-NB                     PIC 9(7).
       01  W-MT                     PIC 9(13)V9(2).
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           OPEN INPUT F-RCU F-REJA F-ATTV
                      F-TRN F-EMI F-ATT F-REJC F-REJI
                      F-HISJ F-HIS F-HISN F-HISA F-CPT F-CPTN
           IF FS-RCU NOT = '00' OR FS-REJA NOT = '00'
              OR FS-ATTV NOT = '00'
              OR FS-TRN NOT = '00' OR FS-EMI NOT = '00'
              OR FS-ATT NOT = '00' OR FS-REJC NOT = '00'
              OR FS-REJI NOT = '00' OR FS-HISJ NOT = '00'
              OR FS-HIS NOT = '00' OR FS-HISN NOT = '00'
              OR FS-HISA NOT = '00'
              OR FS-CPT NOT = '00' OR FS-CPTN NOT = '00'
              DISPLAY 'PGVIRBCL - ERREUR A L''OUVERTURE DES FICHIERS'
              SET W-ERREUR-TECHNIQUE TO TRUE
           ELSE
              PERFORM 1000-TOTALISER-ENTREE
              PERFORM 1100-TOTALISER-RECUS
              PERFORM 1200-TOTALISER-ECARTES
              PERFORM 1300-TOTALISER-VEILLE
              PERFORM 2000-TOTALISER-EMIS
              PERFORM 3000-TOTALISER-ENTREPOSES
              PERFORM 4000-TOTALISER-REJETS
              PERFORM 4400-RAPPROCHER-VEILLE
              PERFORM 4500-TOTALISER-HISTORIQUE
              PERFORM 4600-TERMINER-RAPPROCHEMENT
              PERFORM 4700-COMPARER-COMPTES
              IF NOT W-ERREUR-TECHNIQUE
                 PERFORM 4900-COMPARER-RECEPTION
                 PERFORM 5000-COMPARER
              END-IF
           END-IF
           CLOSE F-RCU F-REJA F-ATTV
                 F-TRN F-EMI F-ATT F-REJC F-REJI F-HISJ F-HIS
                 F-HISN F-HISA F-CPT F-CPTN
           MOVE W-RC TO RETURN-CODE
           GOBACK.

      *    LES MONTANTS NON NUMERIQUES (REJETS RG-06) COMPTENT POUR 0,
      *    COMME DANS LE REJET QUI LES PORTE
       1000-TOTALISER-ENTREE.
           READ F-TRN INTO VIRTRN-ENR
           PERFORM UNTIL FS-TRN NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-ENTREE-NB
              IF TRN-AMOUNT IS NUMERIC
                 ADD TRN-AMOUNT TO W-ENTREE-MT
                     ON SIZE ERROR PERFORM 9200-DEPASSEMENT
                 END-ADD
              END-IF
              IF TRN-ORIGINE = 'E'
                 ADD 1 TO W-RELU-NB
                 IF TRN-AMOUNT IS NUMERIC
                    ADD TRN-AMOUNT TO W-RELU-MT
                        ON SIZE ERROR PERFORM 9200-DEPASSEMENT
                    END-ADD
                 END-IF
              END-IF
              READ F-TRN INTO VIRTRN-ENR
           END-PERFORM
           MOVE 'VIRTRN' TO W-FICHIER
           MOVE FS-TRN   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-ENTREE-NB TO W-NB
           MOVE W-ENTREE-MT TO W-MT
           DISPLAY 'PGVIRBCL;ENTREE;' W-NB ';' W-MT.

      *    AUCUN ENREGISTREMENT : PAS DE REMISE, OU FICHIER ILLISIBLE
       1100-TOTALISER-RECUS.
           READ F-RCU
           PERFORM UNTIL FS-RCU NOT = '00' OR W-ERREUR-TECHNIQUE
              IF RCU-NB-TX IS NUMERIC AND RCU-MONTANT IS NUMERIC
                 ADD RCU-NB-TX TO W-RECU-NB
                     ON SIZE ERROR PERFORM 9200-DEPASSEMENT
                 END-ADD
                 ADD RCU-MONTANT TO W-RECU-MT
                     ON SIZE ERROR PERFORM 9200-DEPASSEMENT
                 END-ADD
              ELSE
                 DISPLAY 'PGVIRBCL - TOTAUX ILLISIBLES DANS VIRRCU'
                 SET W-ERREUR-TECHNIQUE TO TRUE
              END-IF
              READ F-RCU
           END-PERFORM
           MOVE 'VIRRCU' TO W-FICHIER
           MOVE FS-RCU   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-RECU-NB TO W-NB
           MOVE W-RECU-MT TO W-MT
           DISPLAY 'PGVIRBCL;RECUS;' W-NB ';' W-MT.

       1200-TOTALISER-ECARTES.
           READ F-REJA INTO VIRREJ-ENR
           PERFORM UNTIL FS-REJA NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD REJ-NB-TX TO W-ECART-NB
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              ADD REJ-MONTANT TO W-ECART-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              READ F-REJA INTO VIRREJ-ENR
           END-PERFORM
           MOVE 'VIRREJA' TO W-FICHIER
           MOVE FS-REJA   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-ECART-NB TO W-NB
           MOVE W-ECART-MT TO W-MT
           DISPLAY 'PGVIRBCL;ECARTES;' W-NB ';' W-MT.

       1300-TOTALISER-VEILLE.
           READ F-ATTV INTO VIRTRN-ENR
           PERFORM UNTIL FS-ATTV NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-VEILLE-NB
              ADD TRN-AMOUNT TO W-VEILLE-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              READ F-ATTV INTO VIRTRN-ENR
           END-PERFORM
           MOVE 'VIRATTV' TO W-FICHIER
           MOVE FS-ATTV   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-VEILLE-NB TO W-NB
           MOVE W-VEILLE-MT TO W-MT
           DISPLAY 'PGVIRBCL;VEILLE;' W-NB ';' W-MT.

       2000-TOTALISER-EMIS.
           READ F-EMI INTO VIRTRN-ENR
           PERFORM UNTIL FS-EMI NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-EMIS-NB
              ADD TRN-AMOUNT TO W-EMIS-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              READ F-EMI INTO VIRTRN-ENR
           END-PERFORM
           MOVE 'VIREMI' TO W-FICHIER
           MOVE FS-EMI   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-EMIS-NB TO W-NB
           MOVE W-EMIS-MT TO W-MT
           DISPLAY 'PGVIRBCL;EMIS;' W-NB ';' W-MT.

       3000-TOTALISER-ENTREPOSES.
           READ F-ATT INTO VIRTRN-ENR
           PERFORM UNTIL FS-ATT NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-ATT-NB
              ADD TRN-AMOUNT TO W-ATT-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              READ F-ATT INTO VIRTRN-ENR
           END-PERFORM
           MOVE 'VIRATT' TO W-FICHIER
           MOVE FS-ATT   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-ATT-NB TO W-NB
           MOVE W-ATT-MT TO W-MT
           DISPLAY 'PGVIRBCL;ENTREPOSES;' W-NB ';' W-MT.

       4000-TOTALISER-REJETS.
           READ F-REJC INTO VIRREJ-ENR
           PERFORM UNTIL FS-REJC NOT = '00' OR W-ERREUR-TECHNIQUE
              PERFORM 4100-CUMULER-REJET
              READ F-REJC INTO VIRREJ-ENR
           END-PERFORM
           MOVE 'VIRREJC' TO W-FICHIER
           MOVE FS-REJC   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           READ F-REJI INTO VIRREJ-ENR
           PERFORM UNTIL FS-REJI NOT = '00' OR W-ERREUR-TECHNIQUE
              PERFORM 4100-CUMULER-REJET
              READ F-REJI INTO VIRREJ-ENR
           END-PERFORM
           MOVE 'VIRREJI' TO W-FICHIER
           MOVE FS-REJI   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-REJ-NB TO W-NB
           MOVE W-REJ-MT TO W-MT
           DISPLAY 'PGVIRBCL;REJETES;' W-NB ';' W-MT.

       4100-CUMULER-REJET.
           IF REJ-NIVEAU = 'T'
              ADD 1 TO W-REJ-NB
           ELSE
              ADD REJ-NB-TX TO W-REJ-NB
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
           END-IF
           ADD REJ-MONTANT TO W-REJ-MT
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD.

      *----------------------------------------------------------------*
      * PURGE : L'HISTORIQUE DE LA VEILLE PUIS CELUI DU JOUR SONT LUS
      * DANS L'ORDRE. CHAQUE VIREMENT DOIT ETRE, A L'OCTET PRES, LE
      * PROCHAIN DE VIRHISN OU LE PROCHAIN DE VIRHISA.
      *----------------------------------------------------------------*
       4400-RAPPROCHER-VEILLE.
           PERFORM 4420-LIRE-GARDE
           PERFORM 4430-LIRE-ARCHIVE
           READ F-HIS INTO VIRHIS-ENR
           PERFORM UNTIL FS-HIS NOT = '00' OR W-ERREUR-TECHNIQUE
                      OR W-PURGE-KO
              PERFORM 4410-RAPPROCHER-UN-VIREMENT
              READ F-HIS INTO VIRHIS-ENR
           END-PERFORM
           IF W-PURGE-OK
              MOVE 'VIRHIS' TO W-FICHIER
              MOVE FS-HIS   TO W-STATUT
              PERFORM 9000-VERIFIER-FIN
           END-IF.

       4410-RAPPROCHER-UN-VIREMENT.
           EVALUATE TRUE
              WHEN W-PURGE-KO OR W-ERREUR-TECHNIQUE
                 CONTINUE
              WHEN FS-HISN = '00' AND W-HISN-LU = VIRHIS-ENR
                 PERFORM 4420-LIRE-GARDE
              WHEN FS-HISA = '00' AND W-HISA-LU = VIRHIS-ENR
                 ADD 1 TO W-ARC-NB
                 ADD HIS-MONTANT TO W-ARC-MT
                     ON SIZE ERROR PERFORM 9200-DEPASSEMENT
                 END-ADD
                 PERFORM 4430-LIRE-ARCHIVE
              WHEN OTHER
                 DISPLAY 'PGVIRBCL - VIREMENT PERDU PAR LA PURGE '
                         HIS-DATE-TRT ' ' HIS-E2E-ID
                 SET W-PURGE-KO TO TRUE
           END-EVALUATE.

       4420-LIRE-GARDE.
           READ F-HISN INTO W-HISN-LU
           IF FS-HISN NOT = '00'
              MOVE 'VIRHISN' TO W-FICHIER
              MOVE FS-HISN   TO W-STATUT
              PERFORM 9000-VERIFIER-FIN
           END-IF.

       4430-LIRE-ARCHIVE.
           READ F-HISA INTO W-HISA-LU
           IF FS-HISA NOT = '00'
              MOVE 'VIRHISA' TO W-FICHIER
              MOVE FS-HISA   TO W-STATUT
              PERFORM 9000-VERIFIER-FIN
           END-IF.

       4500-TOTALISER-HISTORIQUE.
           READ F-HISJ INTO VIRHIS-ENR
           PERFORM UNTIL FS-HISJ NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-HISJ-NB
              ADD HIS-MONTANT TO W-HISJ-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              PERFORM 4410-RAPPROCHER-UN-VIREMENT
              READ F-HISJ INTO VIRHIS-ENR
           END-PERFORM
           MOVE 'VIRHISJ' TO W-FICHIER
           MOVE FS-HISJ   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           MOVE W-HISJ-NB TO W-NB
           MOVE W-HISJ-MT TO W-MT
           DISPLAY 'PGVIRBCL;HISTORIQUE;' W-NB ';' W-MT.

      *    TOUT EST RAPPROCHE : VIRHISN ET VIRHISA DOIVENT ETRE EPUISES
       4600-TERMINER-RAPPROCHEMENT.
           IF W-PURGE-OK AND NOT W-ERREUR-TECHNIQUE
              IF FS-HISN = '00' OR FS-HISA = '00'
                 DISPLAY 'PGVIRBCL - VIREMENT AJOUTE PAR LA PURGE'
                 SET W-PURGE-KO TO TRUE
              END-IF
           END-IF
           MOVE W-ARC-NB TO W-NB
           MOVE W-ARC-MT TO W-MT
           DISPLAY 'PGVIRBCL;ARCHIVES;' W-NB ';' W-MT.

      *----------------------------------------------------------------*
      * COMPTES AVANT ET APRES : LUS EN PARALLELE, MEME IBAN AU MEME
      * RANG. LE CUMUL DES BAISSES DE SOLDE EST LE TOTAL DEBITE.
      *----------------------------------------------------------------*
       4700-COMPARER-COMPTES.
           READ F-CPT INTO VIRCPT-ENR
           PERFORM UNTIL FS-CPT NOT = '00' OR W-ERREUR-TECHNIQUE
                      OR W-COMPTES-KO
              MOVE CPT-IBAN  TO W-IBAN-AVANT
              MOVE CPT-SOLDE TO W-SOLDE-AVANT
              READ F-CPTN INTO VIRCPT-ENR
              EVALUATE FS-CPTN
                 WHEN '00'
                    PERFORM 4710-COMPARER-UN-COMPTE
                 WHEN '10'
                    DISPLAY 'PGVIRBCL - COMPTE PERDU ' W-IBAN-AVANT
                    SET W-COMPTES-KO TO TRUE
                 WHEN OTHER
                    MOVE 'VIRCPTN' TO W-FICHIER
                    MOVE FS-CPTN   TO W-STATUT
                    PERFORM 9100-ERREUR-LECTURE
              END-EVALUATE
              READ F-CPT INTO VIRCPT-ENR
           END-PERFORM
           IF W-COMPTES-OK
              MOVE 'VIRCPT' TO W-FICHIER
              MOVE FS-CPT   TO W-STATUT
              PERFORM 9000-VERIFIER-FIN
              PERFORM 4720-VERIFIER-FIN-DES-COMPTES
           END-IF
           DISPLAY 'PGVIRBCL;COMPTES;' W-CPT-NB.

       4710-COMPARER-UN-COMPTE.
           IF CPT-IBAN = W-IBAN-AVANT
              ADD 1 TO W-CPT-NB
              ADD W-SOLDE-AVANT TO W-DEBIT-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-ADD
              SUBTRACT CPT-SOLDE FROM W-DEBIT-MT
                  ON SIZE ERROR PERFORM 9200-DEPASSEMENT
              END-SUBTRACT
           ELSE
              DISPLAY 'PGVIRBCL - COMPTE INATTENDU ' CPT-IBAN
              SET W-COMPTES-KO TO TRUE
           END-IF.

      *    VIRCPTN NE DOIT PAS PORTER DE COMPTE DE PLUS QUE VIRCPT
       4720-VERIFIER-FIN-DES-COMPTES.
           IF NOT W-ERREUR-TECHNIQUE
              READ F-CPTN INTO VIRCPT-ENR
              IF FS-CPTN = '00'
                 DISPLAY 'PGVIRBCL - COMPTE INATTENDU ' CPT-IBAN
                 SET W-COMPTES-KO TO TRUE
              ELSE
                 MOVE 'VIRCPTN' TO W-FICHIER
                 MOVE FS-CPTN   TO W-STATUT
                 PERFORM 9000-VERIFIER-FIN
              END-IF
           END-IF.

      *----------------------------------------------------------------*
      * RECEPTION : ENTREE = (RECUS - ECARTES) + ENTREPOT DE LA VEILLE.
      * COMPARE PAR ADDITIONS, POUR NE JAMAIS PASSER SOUS ZERO.
      *----------------------------------------------------------------*
       4900-COMPARER-RECEPTION.
           IF W-RELU-NB NOT = W-VEILLE-NB
              OR W-RELU-MT NOT = W-VEILLE-MT
              DISPLAY 'PGVIRBCL - ENTREPOT DE LA VEILLE MAL RELU'
              SET W-RECEPTION-KO TO TRUE
           END-IF
           ADD W-ENTREE-NB TO W-ECART-NB
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-ENTREE-MT TO W-ECART-MT
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-RELU-NB TO W-RECU-NB
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-RELU-MT TO W-RECU-MT
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           IF W-ECART-NB NOT = W-RECU-NB
              OR W-ECART-MT NOT = W-RECU-MT
              DISPLAY 'PGVIRBCL - REMISE RECUE MAL TRANSMISE'
              SET W-RECEPTION-KO TO TRUE
           END-IF.

       5000-COMPARER.
           MOVE W-EMIS-NB TO W-SORTIE-NB
           MOVE W-EMIS-MT TO W-SORTIE-MT
           ADD W-ATT-NB TO W-SORTIE-NB
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-REJ-NB TO W-SORTIE-NB
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-ATT-MT TO W-SORTIE-MT
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           ADD W-REJ-MT TO W-SORTIE-MT
               ON SIZE ERROR PERFORM 9200-DEPASSEMENT
           END-ADD
           IF NOT W-ERREUR-TECHNIQUE
              IF W-SORTIE-NB = W-ENTREE-NB
                 AND W-SORTIE-MT = W-ENTREE-MT
                 AND W-HISJ-NB = W-EMIS-NB
                 AND W-HISJ-MT = W-EMIS-MT
                 AND W-RECEPTION-OK
                 AND W-PURGE-OK
                 AND W-COMPTES-OK
                 AND W-DEBIT-MT = W-EMIS-MT
                 DISPLAY 'PGVIRBCL;BOUCLAGE;OK'
              ELSE
                 DISPLAY 'PGVIRBCL;BOUCLAGE;KO'
                 SET W-BOUCLAGE-FAUX TO TRUE
              END-IF
           END-IF.

      *----------------------------------------------------------------*
      * UNE LECTURE SE TERMINE PAR LE STATUT 10 (FIN DE FICHIER) ET PAR
      * AUCUN AUTRE : SINON LE TOTAL PORTE SUR UN FICHIER INCOMPLET.
      *----------------------------------------------------------------*
       9000-VERIFIER-FIN.
           IF NOT W-STATUT-FIN AND NOT W-ERREUR-TECHNIQUE
              PERFORM 9100-ERREUR-LECTURE
           END-IF.

       9100-ERREUR-LECTURE.
           DISPLAY 'PGVIRBCL - ERREUR DE LECTURE ' W-FICHIER
                   ' STATUT ' W-STATUT
           SET W-ERREUR-TECHNIQUE TO TRUE.

       9200-DEPASSEMENT.
           DISPLAY 'PGVIRBCL - DEPASSEMENT DE CAPACITE D''UN TOTAL'
           SET W-ERREUR-TECHNIQUE TO TRUE.
