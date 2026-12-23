      *----------------------------------------------------------------
      * VIRRCU - ENREGISTREMENT DE 80 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRRCU-ENR.
      *    001-035 MSGID DE LA REMISE DU JOUR
           05 RCU-MSG-ID           PIC X(35).
      *    036-069 COMPTE DEBITE DU PREMIER LOT
           05 RCU-EMETTEUR         PIC X(34).
           05 FILLER               PIC X(11).
