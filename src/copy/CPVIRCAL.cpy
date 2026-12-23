      *----------------------------------------------------------------
      * CPVIRCAL - ENREGISTREMENT DE 10 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRCAL-ENR.
      *    001-008 JOURS CONSECUTIFS, ORDRE CROISSANT
           05 CAL-DATE             PIC 9(8).
      *    009-009 O JOUR OUVRABLE, N SINON
           05 CAL-OUVRE            PIC X(1).
           05 FILLER               PIC X(1).
