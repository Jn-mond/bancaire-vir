      *----------------------------------------------------------------
      * CPVIRRCU - ENREGISTREMENT DE 100 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRRCU-ENR.
      *    001-035 MSGID DE LA REMISE DU JOUR
           05 RCU-MSG-ID           PIC X(35).
      *    036-069 COMPTE DEBITE DU PREMIER LOT
           05 RCU-EMETTEUR         PIC X(34).
      *    070-073 ESPACES DE DEBUT ET DE FIN, DDFF
           05 RCU-MSG-ID-BORDS     PIC X(4).
      *    074-080 NOMBRE DE VIREMENTS RECUS (RG-20)
           05 RCU-NB-TX            PIC 9(7).
      *    081-095 TOTAL DES VIREMENTS RECUS (RG-20)
           05 RCU-MONTANT          PIC 9(13)V9(2).
           05 FILLER               PIC X(5).
