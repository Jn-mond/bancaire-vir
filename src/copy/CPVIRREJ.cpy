      *----------------------------------------------------------------
      * CPVIRREJ - ENREGISTREMENT DE 200 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRREJ-ENR.
      *    001-035 REMISE D'ORIGINE
           05 REJ-MSG-ID           PIC X(35).
      *    036-070 LOT D'ORIGINE (NIVEAUX L ET T)
           05 REJ-PMTINF-ID        PIC X(35).
      *    071-077 RANG DE LA TRANSACTION (NIVEAU T)
           05 REJ-SEQ              PIC 9(7).
      *    078-112 ENDTOENDID (NIVEAU T)
           05 REJ-E2E-ID           PIC X(35).
      *    113-113 F FICHIER, L LOT, T TRANSACTION
           05 REJ-NIVEAU           PIC X(1).
      *    114-117 CODE ISO 20022 DU MOTIF
           05 REJ-CODE-ISO         PIC X(4).
      *    118-122 REGLE DE GESTION, EX. RG-07
           05 REJ-REGLE            PIC X(5).
      *    123-137 MONTANT REJETE (TRONQUE AU CENTIME)
           05 REJ-MONTANT          PIC 9(13)V9(2).
      *    138-144 NOMBRE DE TRANSACTIONS REJETEES
           05 REJ-NB-TX            PIC 9(7).
      *    145-145 R REMISE DU JOUR, E SORTIE D'ENTREPOT
           05 REJ-ORIGINE          PIC X(1).
      *    146-179 COMPTE DEBITE (REJETS T DU MOTEUR)
           05 REJ-DBTR-IBAN        PIC X(34).
      *    180-183 ESPACES DE DEBUT ET DE FIN, DDFF
           05 REJ-MSG-ID-BORDS     PIC X(4).
      *    184-187 ESPACES DE DEBUT ET DE FIN, DDFF
           05 REJ-PMTINF-ID-BORDS  PIC X(4).
      *    188-191 ESPACES DE DEBUT ET DE FIN, DDFF
           05 REJ-E2E-ID-BORDS     PIC X(4).
           05 FILLER               PIC X(9).
