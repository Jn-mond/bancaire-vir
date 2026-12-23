      *----------------------------------------------------------------
      * CPVIRMSG - ENREGISTREMENT DE 80 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRMSG-ENR.
      *    001-035 MSGID DE LA REMISE
           05 MSG-ID               PIC X(35).
      *    036-069 COMPTE DEBITE DU PREMIER LOT
           05 MSG-EMETTEUR         PIC X(34).
      *    070-077 DATE DE RECEPTION
           05 MSG-DATE             PIC 9(8).
           05 FILLER               PIC X(3).
