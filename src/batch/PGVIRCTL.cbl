       IDENTIFICATION DIVISION.
       PROGRAM-ID. PGVIRCTL.
      *----------------------------------------------------------------*
      * BANCAIRE-VIR - CONTROLE DES VIREMENTS (STEP030 DU JOB VIRJ0100)
      *
      * ENTREES : VIRPRM  PARAMETRES DU JOUR
      *           VIRCAL  CALENDRIER DES JOURS OUVRABLES T2
      *           VIRMSG  REMISES DEJA RECUES (RG-02)
      *           VIRRCU  REMISE DU JOUR, MEME REJETEE PAR L'ADAPTATEUR
      *                   (0 OU 1 ENREGISTREMENT, RG-02)
      *           VIRHIS  HISTORIQUE DES VIREMENTS IMPUTES (RG-14)
      *           VIRTRN  SORTIES D'ENTREPOT + VIREMENTS DU JOUR, LU
      *                   DEUX FOIS (DOUBLONS DE L'ENTREPOT, RG-14)
      * SORTIES : VIRVAL  VIREMENTS A IMPUTER CE JOUR
      *           VIRATT  VIREMENTS ENTREPOSES (DATE FUTURE, RG-16)
      *           VIRREJC REJETS (NIVEAUX F ET T)
      *           VIRMSGN NOUVELLE LISTE DES REMISES RECUES
      *
      * REGLES  : RG-02 RG-05 RG-06 RG-07 RG-08 (FORMAT) RG-10 RG-11
      *           RG-12 RG-13 RG-14 RG-16 RG-17, DANS L'ORDRE DU DOSSIER
      *           DE SPECIFICATIONS : LA PREMIERE REGLE EN ECHEC FIXE LE
      *           MOTIF DU REJET.
      * CODE RETOUR : 0 SANS REJET, 4 AVEC REJETS, 12 ERREUR TECHNIQUE.
      *----------------------------------------------------------------*
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT F-PRM  ASSIGN TO VIRPRM  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-PRM.
           SELECT F-CAL  ASSIGN TO VIRCAL  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-CAL.
           SELECT F-MSG  ASSIGN TO VIRMSG  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-MSG.
           SELECT F-RCU  ASSIGN TO VIRRCU  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-RCU.
           SELECT F-HIS  ASSIGN TO VIRHIS  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-HIS.
           SELECT F-TRN  ASSIGN TO VIRTRN  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-TRN.
           SELECT F-VAL  ASSIGN TO VIRVAL  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-VAL.
           SELECT F-ATT  ASSIGN TO VIRATT  ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-ATT.
           SELECT F-REJ  ASSIGN TO VIRREJC ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-REJ.
           SELECT F-MSGN ASSIGN TO VIRMSGN ORGANIZATION IS SEQUENTIAL
                  FILE STATUS IS FS-MSGN.
       DATA DIVISION.
       FILE SECTION.
       FD  F-PRM  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 80 CHARACTERS.
           COPY CPVIRPRM.
       FD  F-CAL  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 10 CHARACTERS.
           COPY CPVIRCAL.
       FD  F-MSG  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 80 CHARACTERS.
           COPY CPVIRMSG.
       FD  F-RCU  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 100 CHARACTERS.
           COPY CPVIRRCU.
       FD  F-HIS  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
           COPY CPVIRHIS.
       FD  F-TRN  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
           COPY CPVIRTRN.
       FD  F-VAL  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  VAL-ENR                  PIC X(2000).
       FD  F-ATT  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 2000 CHARACTERS.
       01  ATT-ENR                  PIC X(2000).
       FD  F-REJ  RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 200 CHARACTERS.
           COPY CPVIRREJ.
       FD  F-MSGN RECORDING MODE IS F BLOCK CONTAINS 0 RECORDS
                  RECORD CONTAINS 80 CHARACTERS.
       01  MSGN-ENR                 PIC X(80).
       WORKING-STORAGE SECTION.
       01  FS-PRM                   PIC X(2).
       01  FS-CAL                   PIC X(2).
       01  FS-MSG                   PIC X(2).
       01  FS-RCU                   PIC X(2).
       01  FS-HIS                   PIC X(2).
       01  FS-TRN                   PIC X(2).
       01  FS-VAL                   PIC X(2).
       01  FS-ATT                   PIC X(2).
       01  FS-REJ                   PIC X(2).
       01  FS-MSGN                  PIC X(2).
       01  W-RC                     PIC 9(2) VALUE 0.
           88 W-ERREUR-TECHNIQUE    VALUE 12.
       01  W-FICHIER                PIC X(8).
       01  W-STATUT                 PIC X(2).
           88 W-STATUT-OK           VALUE '00'.
           88 W-STATUT-FIN          VALUE '10'.
       01  W-DATE-TRT               PIC 9(8).
       01  W-JOUR-TRT               PIC S9(9) COMP.
       01  W-JOUR                   PIC S9(9) COMP.
       01  W-DATE-EXEC              PIC 9(8).
       01  W-DATE-LUE               PIC 9(8).
       01  W-ANCIENNETE             PIC S9(9) COMP.
       01  W-JOUR-PRECEDENT         PIC S9(9) COMP VALUE 0.
       01  W-CODE                   PIC X(4).
       01  W-REGLE                  PIC X(5).
      *    CALENDRIER : JOURS CONSECUTIFS, CLE CROISSANTE (SEARCH ALL)
       01  W-NB-CAL                 PIC 9(5) COMP VALUE 0.
       01  W-CALENDRIER.
           05 W-CAL OCCURS 1 TO 4000 TIMES DEPENDING ON W-NB-CAL
                 ASCENDING KEY IS W-CAL-DATE INDEXED BY IX-CAL.
              10 W-CAL-DATE         PIC 9(8).
              10 W-CAL-OUVRE        PIC X(1).
      *    REMISES RECUES DANS LA PERIODE DE CONSERVATION (RG-02)
       01  W-NB-MSG                 PIC 9(5) COMP VALUE 0.
       01  W-MAX-MSG                PIC 9(5) COMP VALUE 5000.
       01  W-REMISES.
           05 W-MSG OCCURS 5000 TIMES INDEXED BY IX-MSG.
              10 W-MSG-ID           PIC X(35).
              10 W-MSG-EMETTEUR     PIC X(34).
              10 W-MSG-DATE         PIC 9(8).
              10 FILLER             PIC X(3).
      *    VIREMENTS DEJA ACCEPTES DANS LA PERIODE DE RECHERCHE (RG-14)
       01  W-NB-DBL                 PIC 9(5) COMP VALUE 0.
       01  W-MAX-DBL                PIC 9(5) COMP VALUE 20000.
       01  W-DEJA-VUS.
           05 W-DBL OCCURS 20000 TIMES INDEXED BY IX-DBL.
              10 W-DBL-DBTR-IBAN    PIC X(34).
              10 W-DBL-E2E-ID       PIC X(35).
              10 W-DBL-MONTANT      PIC 9(9)V9(2).
              10 W-DBL-CDTR-IBAN    PIC X(34).
       01  W-TROUVE                 PIC X(1).
           88 W-EST-TROUVE          VALUE 'O'.
      *    REMISE DU JOUR (RG-02)
       01  W-RCU-PRESENCE           PIC X(1) VALUE 'N'.
           88 W-RCU-PRESENTE        VALUE 'O'.
       01  W-RCU-MSG-ID             PIC X(35) VALUE SPACES.
       01  W-RCU-MSG-ID-BORDS       PIC X(4) VALUE SPACES.
       01  W-RCU-EMETTEUR           PIC X(34) VALUE SPACES.
       01  W-GRP-DOUBLON            PIC X(1) VALUE 'N'.
           88 W-GRP-EN-DOUBLE       VALUE 'O'.
       01  W-GRP-NB                 PIC 9(7) VALUE 0.
       01  W-GRP-MONTANT            PIC 9(13)V9(2) VALUE 0.
       01  W-COMPTEURS.
           05 W-NB-LUS              PIC 9(7) VALUE 0.
           05 W-NB-VAL              PIC 9(7) VALUE 0.
           05 W-NB-ATT              PIC 9(7) VALUE 0.
           05 W-NB-REJ              PIC 9(7) VALUE 0.
       COPY CPVIRIBA.
       COPY CPVIRBIC.
       COPY CPVIRMNT.
       COPY CPVIRCAR.
       COPY CPVIRDAT.
       PROCEDURE DIVISION.
       0000-PRINCIPAL.
           PERFORM 1000-INITIALISER
           IF NOT W-ERREUR-TECHNIQUE
              PERFORM 2000-TRAITER-VIREMENTS
           END-IF
           PERFORM 8000-TERMINER
           MOVE W-RC TO RETURN-CODE
           GOBACK.

      *----------------------------------------------------------------*
      * INITIALISATION : PARAMETRES, CALENDRIER, REMISES, HISTORIQUE
      *----------------------------------------------------------------*
       1000-INITIALISER.
           OPEN INPUT  F-PRM F-CAL F-MSG F-RCU F-HIS F-TRN
                OUTPUT F-VAL F-ATT F-REJ F-MSGN
           IF FS-PRM NOT = '00' OR FS-CAL NOT = '00'
              OR FS-MSG NOT = '00' OR FS-HIS NOT = '00'
              OR FS-TRN NOT = '00' OR FS-VAL NOT = '00'
              OR FS-ATT NOT = '00' OR FS-REJ NOT = '00'
              OR FS-MSGN NOT = '00' OR FS-RCU NOT = '00'
              DISPLAY 'PGVIRCTL - ERREUR A L''OUVERTURE DES FICHIERS'
              MOVE 12 TO W-RC
           ELSE
              READ F-PRM
              IF FS-PRM NOT = '00'
                 DISPLAY 'PGVIRCTL - VIRPRM ABSENT OU ILLISIBLE '
                         FS-PRM
                 MOVE 12 TO W-RC
              ELSE
                 PERFORM 1050-LIRE-PARAMETRES
                 PERFORM 1100-CHARGER-CALENDRIER
                 PERFORM 1200-CHARGER-REMISES
                 PERFORM 1250-LIRE-REMISE-DU-JOUR
                 PERFORM 1300-CHARGER-HISTORIQUE
                 PERFORM 1400-CHARGER-ENTREPOT
              END-IF
           END-IF.

       1050-LIRE-PARAMETRES.
           MOVE 'VIRPRM' TO W-FICHIER
           IF PRM-FIN-ADR-NS IS NOT NUMERIC
              OR PRM-DUREE-MSG IS NOT NUMERIC
              OR PRM-DUREE-DOUBLON IS NOT NUMERIC
              OR PRM-HORIZON IS NOT NUMERIC
              PERFORM 9300-DONNEE-INVALIDE
           END-IF
           IF PRM-DATE-TRT IS NUMERIC
              MOVE PRM-DATE-TRT TO W-DATE-LUE
           ELSE
              MOVE 0 TO W-DATE-LUE
           END-IF
           PERFORM 1060-CONVERTIR-DATE
           MOVE W-DATE-LUE TO W-DATE-TRT
           MOVE W-JOUR     TO W-JOUR-TRT.

      *    DATE AAAAMMJJ DE W-DATE-LUE EN NUMERO DE JOUR DANS W-JOUR.
      *    UNE DATE IMPOSSIBLE (31 FEVRIER, ZONE A BLANC) REND 12 :
      *    ELLE FAUSSERAIT LES CONTROLES DE DOUBLON.
       1060-CONVERTIR-DATE.
           MOVE W-DATE-LUE TO VDT-DATE
           CALL 'SPVIRDAT' USING VDT-PARMS
           MOVE VDT-JOUR TO W-JOUR
           IF NOT VDT-OK AND NOT W-ERREUR-TECHNIQUE
              PERFORM 9300-DONNEE-INVALIDE
           END-IF.

       1100-CHARGER-CALENDRIER.
           READ F-CAL
           PERFORM UNTIL FS-CAL NOT = '00' OR W-ERREUR-TECHNIQUE
              IF W-NB-CAL >= 4000
                 DISPLAY 'PGVIRCTL - CALENDRIER TROP LONG'
                 MOVE 12 TO W-RC
              ELSE
                 MOVE 'VIRCAL' TO W-FICHIER
                 IF CAL-DATE IS NUMERIC
                    MOVE CAL-DATE TO W-DATE-LUE
                 ELSE
                    MOVE 0 TO W-DATE-LUE
                 END-IF
                 PERFORM 1060-CONVERTIR-DATE
                 IF CAL-OUVRE NOT = 'O' AND NOT = 'N'
                    PERFORM 9300-DONNEE-INVALIDE
                 END-IF
                 IF W-NB-CAL > 0
                    AND W-JOUR NOT = W-JOUR-PRECEDENT + 1
                    DISPLAY 'PGVIRCTL - CALENDRIER NON CONSECUTIF '
                            CAL-DATE
                    MOVE 12 TO W-RC
                 END-IF
                 MOVE W-JOUR TO W-JOUR-PRECEDENT
                 ADD 1 TO W-NB-CAL
                 MOVE W-DATE-LUE TO W-CAL-DATE (W-NB-CAL)
                 MOVE CAL-OUVRE TO W-CAL-OUVRE (W-NB-CAL)
              END-IF
              READ F-CAL
           END-PERFORM
           MOVE 'VIRCAL' TO W-FICHIER
           MOVE FS-CAL TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           IF W-NB-CAL = 0
              DISPLAY 'PGVIRCTL - CALENDRIER VIDE'
              MOVE 12 TO W-RC
           ELSE
              PERFORM 1150-SITUER-DATE-DU-JOUR
           END-IF.

      *    UNE DATE DE TRAITEMENT HORS CALENDRIER EST UNE ERREUR DE
      *    SAISIE : MEME SANS VIREMENT, ELLE VIDERAIT L'HISTORIQUE
      *    (PGVIRPUR) ET LES REMISES RECUES.
       1150-SITUER-DATE-DU-JOUR.
           IF NOT W-ERREUR-TECHNIQUE
              IF W-DATE-TRT < W-CAL-DATE (1)
                 OR W-DATE-TRT > W-CAL-DATE (W-NB-CAL)
                 DISPLAY 'PGVIRCTL - DATE DE TRAITEMENT '
                         'HORS CALENDRIER ' W-DATE-TRT
                 SET W-ERREUR-TECHNIQUE TO TRUE
              END-IF
           END-IF.

      *    SEULES LES REMISES DE LA PERIODE DE CONSERVATION SONT GARDEES
       1200-CHARGER-REMISES.
           READ F-MSG
           PERFORM UNTIL FS-MSG NOT = '00' OR W-ERREUR-TECHNIQUE
              MOVE 'VIRMSG' TO W-FICHIER
              IF MSG-DATE IS NUMERIC
                 MOVE MSG-DATE TO W-DATE-LUE
              ELSE
                 MOVE 0 TO W-DATE-LUE
              END-IF
              PERFORM 1060-CONVERTIR-DATE
              SUBTRACT W-JOUR FROM W-JOUR-TRT GIVING W-ANCIENNETE
              IF W-ANCIENNETE <= PRM-DUREE-MSG
                 PERFORM 1210-AJOUTER-REMISE
                 IF NOT W-ERREUR-TECHNIQUE
                    MOVE MSG-ID       TO W-MSG-ID (W-NB-MSG)
                    MOVE MSG-EMETTEUR TO W-MSG-EMETTEUR (W-NB-MSG)
                    MOVE MSG-DATE     TO W-MSG-DATE (W-NB-MSG)
                 END-IF
              END-IF
              READ F-MSG
           END-PERFORM
           MOVE 'VIRMSG' TO W-FICHIER
           MOVE FS-MSG TO W-STATUT
           PERFORM 9000-VERIFIER-FIN.

       1210-AJOUTER-REMISE.
           IF W-NB-MSG >= W-MAX-MSG
              DISPLAY 'PGVIRCTL - TABLE DES REMISES PLEINE'
              MOVE 12 TO W-RC
           ELSE
              ADD 1 TO W-NB-MSG
              MOVE SPACES TO W-MSG (W-NB-MSG)
           END-IF.

      *    RG-02 : LA REMISE DU JOUR EST RETENUE DES SA RECEPTION, MEME
      *    SI L'ADAPTATEUR EN A REJETE TOUT OU PARTIE (ADR 0010).
       1250-LIRE-REMISE-DU-JOUR.
           MOVE 'VIRRCU' TO W-FICHIER
           READ F-RCU
           IF FS-RCU = '00' AND NOT W-ERREUR-TECHNIQUE
              SET W-RCU-PRESENTE TO TRUE
              MOVE RCU-MSG-ID   TO W-RCU-MSG-ID
              MOVE RCU-MSG-ID-BORDS TO W-RCU-MSG-ID-BORDS
              MOVE RCU-EMETTEUR TO W-RCU-EMETTEUR
              IF W-RCU-EMETTEUR = SPACES
                 PERFORM 9300-DONNEE-INVALIDE
              ELSE
                 PERFORM 1260-RETENIR-REMISE
              END-IF
              READ F-RCU
              IF FS-RCU = '00'
                 DISPLAY 'PGVIRCTL - PLUS D''UNE REMISE DANS VIRRCU'
                 SET W-ERREUR-TECHNIQUE TO TRUE
              END-IF
           END-IF
           MOVE 'VIRRCU' TO W-FICHIER
           MOVE FS-RCU TO W-STATUT
           PERFORM 9000-VERIFIER-FIN.

      *    DEJA RECUE DU MEME EMETTEUR : TOUTE LA REMISE SERA REJETEE.
      *    SINON, ELLE EST INSCRITE A LA DATE DU JOUR.
       1260-RETENIR-REMISE.
           MOVE 'N' TO W-TROUVE
           PERFORM VARYING IX-MSG FROM 1 BY 1
                   UNTIL IX-MSG > W-NB-MSG OR W-EST-TROUVE
              IF W-MSG-ID (IX-MSG) = W-RCU-MSG-ID
                 AND W-MSG-EMETTEUR (IX-MSG) = W-RCU-EMETTEUR
                 MOVE 'O' TO W-TROUVE
              END-IF
           END-PERFORM
           IF W-EST-TROUVE
              SET W-GRP-EN-DOUBLE TO TRUE
           ELSE
              PERFORM 1210-AJOUTER-REMISE
              IF NOT W-ERREUR-TECHNIQUE
                 MOVE W-RCU-MSG-ID   TO W-MSG-ID (W-NB-MSG)
                 MOVE W-RCU-EMETTEUR TO W-MSG-EMETTEUR (W-NB-MSG)
                 MOVE W-DATE-TRT     TO W-MSG-DATE (W-NB-MSG)
              END-IF
           END-IF.

       1300-CHARGER-HISTORIQUE.
           READ F-HIS
           PERFORM UNTIL FS-HIS NOT = '00' OR W-ERREUR-TECHNIQUE
              MOVE 'VIRHIS'     TO W-FICHIER
              IF HIS-DATE-TRT IS NUMERIC
                 MOVE HIS-DATE-TRT TO W-DATE-LUE
              ELSE
                 MOVE 0 TO W-DATE-LUE
              END-IF
              PERFORM 1060-CONVERTIR-DATE
              IF HIS-MONTANT IS NOT NUMERIC
                 PERFORM 9300-DONNEE-INVALIDE
              END-IF
              SUBTRACT W-JOUR FROM W-JOUR-TRT GIVING W-ANCIENNETE
              IF W-ANCIENNETE <= PRM-DUREE-DOUBLON
                 PERFORM 1310-AJOUTER-DEJA-VU
                 IF NOT W-ERREUR-TECHNIQUE
                    MOVE HIS-DBTR-IBAN TO W-DBL-DBTR-IBAN (W-NB-DBL)
                    MOVE HIS-E2E-ID    TO W-DBL-E2E-ID (W-NB-DBL)
                    MOVE HIS-MONTANT   TO W-DBL-MONTANT (W-NB-DBL)
                    MOVE HIS-CDTR-IBAN TO W-DBL-CDTR-IBAN (W-NB-DBL)
                 END-IF
              END-IF
              READ F-HIS
           END-PERFORM
           MOVE 'VIRHIS' TO W-FICHIER
           MOVE FS-HIS TO W-STATUT
           PERFORM 9000-VERIFIER-FIN.

      *    RG-14 : UN VIREMENT QUI ATTEND SON ECHEANCE A DEJA ETE
      *    ACCEPTE. IL N'EST PAS ENCORE DANS VIRHIS : SANS CETTE
      *    PREMIERE LECTURE, SON DOUBLE SERAIT PAYE. ELLE NE DEPEND PAS
      *    DE L'ORDRE DE VIRTRN, ET VERIFIE TOUT LE FICHIER AVANT LA
      *    PREMIERE ECRITURE.
       1400-CHARGER-ENTREPOT.
           READ F-TRN
           PERFORM UNTIL FS-TRN NOT = '00' OR W-ERREUR-TECHNIQUE
              EVALUATE TRUE
                 WHEN NOT TRN-FORMAT-OK
                    MOVE 'VIRTRN' TO W-FICHIER
                    PERFORM 9300-DONNEE-INVALIDE
                 WHEN TRN-ORIGINE = 'R'
                    IF NOT W-RCU-PRESENTE
                       OR TRN-MSG-ID NOT = W-RCU-MSG-ID
                       DISPLAY 'PGVIRCTL - REMISE ABSENTE DE VIRRCU '
                               TRN-MSG-ID
                       SET W-ERREUR-TECHNIQUE TO TRUE
                    END-IF
                 WHEN TRN-ORIGINE = 'E'
                    PERFORM 1310-AJOUTER-DEJA-VU
                    IF NOT W-ERREUR-TECHNIQUE
                       PERFORM 1320-RETENIR-VIREMENT
                    END-IF
                 WHEN OTHER
                    MOVE 'VIRTRN' TO W-FICHIER
                    PERFORM 9300-DONNEE-INVALIDE
              END-EVALUATE
              READ F-TRN
           END-PERFORM
           MOVE 'VIRTRN' TO W-FICHIER
           MOVE FS-TRN   TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           IF NOT W-ERREUR-TECHNIQUE
              CLOSE F-TRN
              OPEN INPUT F-TRN
              IF FS-TRN NOT = '00'
                 DISPLAY 'PGVIRCTL - REOUVERTURE DE VIRTRN ' FS-TRN
                 SET W-ERREUR-TECHNIQUE TO TRUE
              END-IF
           END-IF.

       1310-AJOUTER-DEJA-VU.
           IF W-NB-DBL >= W-MAX-DBL
              DISPLAY 'PGVIRCTL - TABLE DES DOUBLONS PLEINE'
              MOVE 12 TO W-RC
           ELSE
              ADD 1 TO W-NB-DBL
           END-IF.

       1320-RETENIR-VIREMENT.
           MOVE TRN-DBTR-IBAN TO W-DBL-DBTR-IBAN (W-NB-DBL)
           MOVE TRN-E2E-ID    TO W-DBL-E2E-ID (W-NB-DBL)
           MOVE TRN-AMOUNT    TO W-DBL-MONTANT (W-NB-DBL)
           MOVE TRN-CDTR-IBAN TO W-DBL-CDTR-IBAN (W-NB-DBL).

      *----------------------------------------------------------------*
      * BOUCLE PRINCIPALE. UNE REMISE DEJA RECUE EST REJETEE EN ENTIER
      * (RG-02) : SES VIREMENTS SONT SEULEMENT COMPTES
      *----------------------------------------------------------------*
       2000-TRAITER-VIREMENTS.
           READ F-TRN
           PERFORM UNTIL FS-TRN NOT = '00' OR W-ERREUR-TECHNIQUE
              ADD 1 TO W-NB-LUS
              IF TRN-ORIGINE = 'R' AND W-GRP-EN-DOUBLE
                 ADD 1 TO W-GRP-NB
                 IF TRN-AMOUNT IS NUMERIC
                    ADD TRN-AMOUNT TO W-GRP-MONTANT
                       ON SIZE ERROR
                          MOVE 'VIRTRN' TO W-FICHIER
                          PERFORM 9300-DONNEE-INVALIDE
                    END-ADD
                 END-IF
              ELSE
                 PERFORM 3000-CONTROLER-VIREMENT
              END-IF
              READ F-TRN
           END-PERFORM
           MOVE 'VIRTRN' TO W-FICHIER
           MOVE FS-TRN TO W-STATUT
           PERFORM 9000-VERIFIER-FIN
           PERFORM 2100-CLORE-REMISE.

       2100-CLORE-REMISE.
           IF W-GRP-EN-DOUBLE AND W-GRP-NB > 0
              MOVE SPACES        TO VIRREJ-ENR
              MOVE W-RCU-MSG-ID  TO REJ-MSG-ID
              MOVE W-RCU-MSG-ID-BORDS TO REJ-MSG-ID-BORDS
              MOVE 0             TO REJ-SEQ
              MOVE 'F'           TO REJ-NIVEAU
              MOVE 'AM05'        TO REJ-CODE-ISO
              MOVE 'RG-02'       TO REJ-REGLE
              MOVE W-GRP-MONTANT TO REJ-MONTANT
              MOVE W-GRP-NB      TO REJ-NB-TX
              MOVE 'R'           TO REJ-ORIGINE
              PERFORM 7000-ECRIRE-REJET
           END-IF.

      *----------------------------------------------------------------*
      * CONTROLES D'UN VIREMENT, DANS L'ORDRE DES REGLES
      *----------------------------------------------------------------*
       3000-CONTROLER-VIREMENT.
           MOVE SPACES TO W-CODE W-REGLE
           PERFORM 3100-DEVISE
           IF W-CODE = SPACES PERFORM 3200-MONTANT END-IF
           IF W-CODE = SPACES PERFORM 3300-IBAN-BENEFICIAIRE END-IF
           IF W-CODE = SPACES PERFORM 3400-IBAN-DONNEUR END-IF
           IF W-CODE = SPACES PERFORM 3500-BIC END-IF
           IF W-CODE = SPACES PERFORM 3600-NOMS END-IF
           IF W-CODE = SPACES PERFORM 3700-CARACTERES END-IF
           IF W-CODE = SPACES PERFORM 3800-IDENTIFIANT-MOTIF END-IF
           IF W-CODE = SPACES AND TRN-ORIGINE = 'R'
              PERFORM 3900-DOUBLON
           END-IF
           IF W-CODE = SPACES PERFORM 4000-DATER END-IF
           IF W-CODE = SPACES PERFORM 4500-ADRESSES END-IF
           IF W-ERREUR-TECHNIQUE
              CONTINUE
           ELSE
              IF W-CODE NOT = SPACES
                 PERFORM 6000-REJETER-VIREMENT
              ELSE
                 PERFORM 5000-ORIENTER-VIREMENT
              END-IF
           END-IF.

      *    RG-05 : EURO UNIQUEMENT
       3100-DEVISE.
           IF TRN-CCY NOT = 'EUR'
              MOVE 'AM03'  TO W-CODE
              MOVE 'RG-05' TO W-REGLE
           END-IF.

      *    RG-06 : BORNES ET DECIMALES (SECONDE BARRIERE, ADR 0004)
       3200-MONTANT.
           MOVE VIRTRN-ENR (288:11) TO VMT-MONTANT-X
           MOVE TRN-AMT-FLAG        TO VMT-INDIC
           CALL 'SPVIRMNT' USING VMT-PARMS
           IF NOT VMT-OK
              MOVE VMT-CODE-ISO TO W-CODE
              MOVE 'RG-06'      TO W-REGLE
           END-IF.

      *    RG-07 : IBAN DU BENEFICIAIRE
       3300-IBAN-BENEFICIAIRE.
           MOVE TRN-CDTR-IBAN TO VIB-IBAN
           CALL 'SPVIRIBA' USING VIB-PARMS
           IF NOT VIB-OK
              MOVE VIB-CODE-ISO TO W-CODE
              MOVE 'RG-07'      TO W-REGLE
           END-IF.

      *    RG-08, VOLET FORMAT : IBAN DU DONNEUR D'ORDRE
      *    (LE COMPTE TENU PAR LA BANQUE EST VERIFIE PAR PGVIRIMP)
       3400-IBAN-DONNEUR.
           MOVE TRN-DBTR-IBAN TO VIB-IBAN
           CALL 'SPVIRIBA' USING VIB-PARMS
           IF NOT VIB-OK
              MOVE VIB-CODE-ISO TO W-CODE
              MOVE 'RG-08'      TO W-REGLE
           END-IF.

      *    RG-10 : BIC DE LA BANQUE DU DONNEUR, PUIS DU BENEFICIAIRE
       3500-BIC.
           MOVE TRN-DBTR-BIC TO VBC-BIC
           CALL 'SPVIRBIC' USING VBC-PARMS
           IF VBC-OK
              MOVE TRN-CDTR-BIC TO VBC-BIC
              CALL 'SPVIRBIC' USING VBC-PARMS
           END-IF
           IF NOT VBC-OK
              MOVE VBC-CODE-ISO TO W-CODE
              MOVE 'RG-10'      TO W-REGLE
           END-IF.

      *    RG-11 : NOMS PRESENTS ET D'AU PLUS 70 CARACTERES
       3600-NOMS.
           EVALUATE TRUE
              WHEN TRN-DBTR-NAME = SPACES OR TRN-NOM-FLAG = 'D'
                 MOVE 'RR02'  TO W-CODE
                 MOVE 'RG-11' TO W-REGLE
              WHEN TRN-CDTR-NAME = SPACES OR TRN-NOM-FLAG = 'C'
                 MOVE 'RR03'  TO W-CODE
                 MOVE 'RG-11' TO W-REGLE
              WHEN OTHER
                 CONTINUE
           END-EVALUATE.

      *    RG-12 : JEU DE CARACTERES LATIN, REGLES DU '/'
       3700-CARACTERES.
           MOVE 'I' TO VCR-TYPE
           MOVE TRN-MSG-ID TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-PMTINF-ID TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-E2E-ID TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE 'L' TO VCR-TYPE
           MOVE TRN-DBTR-NAME TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-NAME TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-RMT-USTRD TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           PERFORM 3720-ADRESSE-DONNEUR
           PERFORM 3730-ADRESSE-BENEFICIAIRE.

      *    UNE ZONE VIDE EST CONFORME : INUTILE D'APPELER SPVIRCAR
       3710-VERIFIER-TEXTE.
           IF W-CODE = SPACES AND VCR-TEXTE NOT = SPACES
              CALL 'SPVIRCAR' USING VCR-PARMS
              IF NOT VCR-OK
                 MOVE VCR-CODE-ISO TO W-CODE
                 MOVE 'RG-12'      TO W-REGLE
              END-IF
           END-IF.

      *    L'ADRESSE PART TELLE QUELLE DANS LE PACS.008 : CHAQUE ZONE
      *    EST CONTROLEE (LE PAYS L'EST PAR LE SCHEMA EPC)
       3720-ADRESSE-DONNEUR.
           MOVE TRN-DBTR-DEPT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-SUB-DEPT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-STREET TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-BLDG-NB TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-BLDG-NAME TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-FLOOR TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-PO-BOX TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-ROOM TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-POST-CD TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-TOWN TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-TOWN-LOC TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-DISTRICT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-CTRY-SUB TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-ADR-LINE-1 TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-DBTR-ADR-LINE-2 TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE.

       3730-ADRESSE-BENEFICIAIRE.
           MOVE TRN-CDTR-DEPT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-SUB-DEPT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-STREET TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-BLDG-NB TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-BLDG-NAME TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-FLOOR TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-PO-BOX TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-ROOM TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-POST-CD TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-TOWN TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-TOWN-LOC TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-DISTRICT TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-CTRY-SUB TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-ADR-LINE-1 TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE
           MOVE TRN-CDTR-ADR-LINE-2 TO VCR-TEXTE
           PERFORM 3710-VERIFIER-TEXTE.

      *    RG-13 : IDENTIFIANT DE BOUT EN BOUT ET MOTIF UNIQUE
       3800-IDENTIFIANT-MOTIF.
           IF TRN-E2E-ID = SPACES OR TRN-RMT-COUNT > 1
              MOVE 'FF01'  TO W-CODE
              MOVE 'RG-13' TO W-REGLE
           END-IF.

      *    RG-14 : MEME COMPTE DEBITE, IDENTIFIANT, MONTANT ET
      *    BENEFICIAIRE DEJA ACCEPTES DANS LA PERIODE DE RECHERCHE
       3900-DOUBLON.
           MOVE 'N' TO W-TROUVE
           PERFORM VARYING IX-DBL FROM 1 BY 1
                   UNTIL IX-DBL > W-NB-DBL OR W-EST-TROUVE
              IF W-DBL-DBTR-IBAN (IX-DBL) = TRN-DBTR-IBAN
                 AND W-DBL-E2E-ID (IX-DBL) = TRN-E2E-ID
                 AND W-DBL-MONTANT (IX-DBL) = TRN-AMOUNT
                 AND W-DBL-CDTR-IBAN (IX-DBL) = TRN-CDTR-IBAN
                 MOVE 'O' TO W-TROUVE
              END-IF
           END-PERFORM
           IF W-EST-TROUVE
              MOVE 'AM05'  TO W-CODE
              MOVE 'RG-14' TO W-REGLE
           END-IF.

      *----------------------------------------------------------------*
      * RG-16 : DATE D'EXECUTION. DATE PASSEE OU DU JOUR : JOUR DE
      * TRAITEMENT. JOUR NON OUVRABLE : JOUR OUVRABLE SUIVANT. AU-DELA
      * DE L'HORIZON D'ENTREPOSAGE : REJET DT01 (CHOIX PROJET).
      * DATE DEMANDEE IMPOSSIBLE : DONNEE CORROMPUE, CODE 12.
      *----------------------------------------------------------------*
       4000-DATER.
           MOVE 'VIRTRN' TO W-FICHIER
           IF TRN-REQ-DATE IS NUMERIC
              MOVE TRN-REQ-DATE TO W-DATE-LUE
           ELSE
              MOVE 0 TO W-DATE-LUE
           END-IF
           PERFORM 1060-CONVERTIR-DATE
           IF NOT W-ERREUR-TECHNIQUE
              PERFORM 4050-CHOISIR-DATE
           END-IF.

       4050-CHOISIR-DATE.
           IF W-DATE-LUE > W-DATE-TRT
              MOVE W-DATE-LUE TO W-DATE-EXEC
              SUBTRACT W-JOUR-TRT FROM W-JOUR
           ELSE
              MOVE W-DATE-TRT TO W-DATE-EXEC
              MOVE 0 TO W-JOUR
           END-IF
           IF W-JOUR > PRM-HORIZON
              MOVE 'DT01'  TO W-CODE
              MOVE 'RG-16' TO W-REGLE
           ELSE
              SEARCH ALL W-CAL
                 AT END
                    DISPLAY 'PGVIRCTL - DATE HORS CALENDRIER '
                            W-DATE-EXEC
                    MOVE 12 TO W-RC
                 WHEN W-CAL-DATE (IX-CAL) = W-DATE-EXEC
                    PERFORM 4100-JOUR-OUVRABLE-SUIVANT
              END-SEARCH
           END-IF.

       4100-JOUR-OUVRABLE-SUIVANT.
           PERFORM UNTIL W-CAL-OUVRE (IX-CAL) = 'O'
                      OR W-ERREUR-TECHNIQUE
              IF IX-CAL >= W-NB-CAL
                 DISPLAY 'PGVIRCTL - CALENDRIER TROP COURT'
                 MOVE 12 TO W-RC
              ELSE
                 SET IX-CAL UP BY 1
              END-IF
           END-PERFORM
           MOVE W-CAL-DATE (IX-CAL) TO W-DATE-EXEC.

      *----------------------------------------------------------------*
      * RG-17 : ADRESSES. STRUCTUREE OU HYBRIDE : VILLE ET PAYS
      * OBLIGATOIRES. NON STRUCTUREE : ACCEPTEE JUSQU'A LA DATE DE FIN
      * PARAMETREE (0 = DATE NON FIXEE PAR L'EPC).
      *----------------------------------------------------------------*
       4500-ADRESSES.
           EVALUATE TRN-DBTR-ADR-TYP
              WHEN 'S'
              WHEN 'H'
                 IF TRN-DBTR-TOWN = SPACES OR TRN-DBTR-CTRY = SPACES
                    MOVE 'RR02' TO W-CODE
                 END-IF
              WHEN 'U'
                 IF PRM-FIN-ADR-NS > 0
                    AND W-DATE-TRT >= PRM-FIN-ADR-NS
                    MOVE 'RR02' TO W-CODE
                 END-IF
              WHEN ' '
                 CONTINUE
              WHEN OTHER
                 MOVE 'RR02' TO W-CODE
           END-EVALUATE
           IF W-CODE = SPACES
              EVALUATE TRN-CDTR-ADR-TYP
                 WHEN 'S'
                 WHEN 'H'
                    IF TRN-CDTR-TOWN = SPACES
                       OR TRN-CDTR-CTRY = SPACES
                       MOVE 'RR03' TO W-CODE
                    END-IF
                 WHEN 'U'
                    IF PRM-FIN-ADR-NS > 0
                       AND W-DATE-TRT >= PRM-FIN-ADR-NS
                       MOVE 'RR03' TO W-CODE
                    END-IF
                 WHEN ' '
                    CONTINUE
                 WHEN OTHER
                    MOVE 'RR03' TO W-CODE
              END-EVALUATE
           END-IF
           IF W-CODE NOT = SPACES
              MOVE 'RG-17' TO W-REGLE
           END-IF.

      *----------------------------------------------------------------*
      * ORIENTATION : A IMPUTER CE JOUR, OU ENTREPOSE
      *----------------------------------------------------------------*
       5000-ORIENTER-VIREMENT.
           MOVE W-DATE-EXEC TO TRN-DATE-EXEC
           IF W-DATE-EXEC > W-DATE-TRT
              WRITE ATT-ENR FROM VIRTRN-ENR
              MOVE 'VIRATT' TO W-FICHIER
              MOVE FS-ATT TO W-STATUT
              PERFORM 9100-VERIFIER-ECRITURE
              ADD 1 TO W-NB-ATT
           ELSE
              WRITE VAL-ENR FROM VIRTRN-ENR
              MOVE 'VIRVAL' TO W-FICHIER
              MOVE FS-VAL TO W-STATUT
              PERFORM 9100-VERIFIER-ECRITURE
              ADD 1 TO W-NB-VAL
           END-IF
           IF TRN-ORIGINE = 'R'
              PERFORM 1310-AJOUTER-DEJA-VU
              IF NOT W-ERREUR-TECHNIQUE
                 PERFORM 1320-RETENIR-VIREMENT
              END-IF
           END-IF.

       6000-REJETER-VIREMENT.
           MOVE SPACES        TO VIRREJ-ENR
           MOVE TRN-MSG-ID    TO REJ-MSG-ID
           MOVE TRN-PMTINF-ID TO REJ-PMTINF-ID
           MOVE TRN-SEQ       TO REJ-SEQ
           MOVE TRN-E2E-ID    TO REJ-E2E-ID
           MOVE 'T'           TO REJ-NIVEAU
           MOVE W-CODE        TO REJ-CODE-ISO
           MOVE W-REGLE       TO REJ-REGLE
           IF TRN-AMOUNT IS NUMERIC
              MOVE TRN-AMOUNT TO REJ-MONTANT
           ELSE
              MOVE 0 TO REJ-MONTANT
           END-IF
           MOVE 1             TO REJ-NB-TX
           MOVE TRN-ORIGINE   TO REJ-ORIGINE
           MOVE TRN-DBTR-IBAN TO REJ-DBTR-IBAN
           MOVE TRN-MSG-ID-BORDS    TO REJ-MSG-ID-BORDS
           MOVE TRN-PMTINF-ID-BORDS TO REJ-PMTINF-ID-BORDS
           MOVE TRN-E2E-ID-BORDS    TO REJ-E2E-ID-BORDS
           PERFORM 7000-ECRIRE-REJET.

       7000-ECRIRE-REJET.
           WRITE VIRREJ-ENR
           MOVE 'VIRREJC' TO W-FICHIER
           MOVE FS-REJ TO W-STATUT
           PERFORM 9100-VERIFIER-ECRITURE
           ADD 1 TO W-NB-REJ
           IF W-RC < 4
              MOVE 4 TO W-RC
           END-IF.

      *----------------------------------------------------------------*
      * FIN : LISTE DES REMISES, COMPTE RENDU, FERMETURES
      *----------------------------------------------------------------*
       8000-TERMINER.
           IF NOT W-ERREUR-TECHNIQUE
              PERFORM VARYING IX-MSG FROM 1 BY 1
                      UNTIL IX-MSG > W-NB-MSG OR W-ERREUR-TECHNIQUE
                 WRITE MSGN-ENR FROM W-MSG (IX-MSG)
                 MOVE 'VIRMSGN' TO W-FICHIER
                 MOVE FS-MSGN TO W-STATUT
                 PERFORM 9100-VERIFIER-ECRITURE
              END-PERFORM
           END-IF
           DISPLAY 'PGVIRCTL;LUS;' W-NB-LUS
           DISPLAY 'PGVIRCTL;A IMPUTER;' W-NB-VAL
           DISPLAY 'PGVIRCTL;ENTREPOSES;' W-NB-ATT
           DISPLAY 'PGVIRCTL;REJETS;' W-NB-REJ
           CLOSE F-PRM F-CAL F-MSG F-RCU F-HIS F-TRN
                 F-VAL F-ATT F-REJ F-MSGN
           MOVE 'VIRVAL' TO W-FICHIER
           MOVE FS-VAL TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIRATT' TO W-FICHIER
           MOVE FS-ATT TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIRREJC' TO W-FICHIER
           MOVE FS-REJ TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE
           MOVE 'VIRMSGN' TO W-FICHIER
           MOVE FS-MSGN TO W-STATUT
           PERFORM 9200-VERIFIER-FERMETURE.

      *----------------------------------------------------------------*
      * CONTROLE DES ENTREES-SORTIES. SEUL LE STATUT 10 TERMINE UNE
      * LECTURE, SEUL LE STATUT 00 VALIDE UNE ECRITURE : TOUT AUTRE
      * STATUT REND 12 ET LA CHAINE S'ARRETE SANS RIEN VALIDER.
      *----------------------------------------------------------------*
       9000-VERIFIER-FIN.
           IF NOT W-STATUT-FIN AND NOT W-ERREUR-TECHNIQUE
              DISPLAY 'PGVIRCTL - ERREUR DE LECTURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9100-VERIFIER-ECRITURE.
           IF NOT W-STATUT-OK
              DISPLAY 'PGVIRCTL - ERREUR D''ECRITURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9200-VERIFIER-FERMETURE.
           IF NOT W-STATUT-OK AND NOT W-ERREUR-TECHNIQUE
              DISPLAY 'PGVIRCTL - ERREUR DE FERMETURE ' W-FICHIER
                      ' STATUT ' W-STATUT
              SET W-ERREUR-TECHNIQUE TO TRUE
           END-IF.

       9300-DONNEE-INVALIDE.
           DISPLAY 'PGVIRCTL - DONNEE INVALIDE DANS ' W-FICHIER
           SET W-ERREUR-TECHNIQUE TO TRUE.
