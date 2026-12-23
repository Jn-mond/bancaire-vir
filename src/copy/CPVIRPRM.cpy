      *----------------------------------------------------------------
      * CPVIRPRM - ENREGISTREMENT DE 80 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRPRM-ENR.
      *    001-008 DATE DE TRAITEMENT
           05 PRM-DATE-TRT         PIC 9(8).
      *    009-016 FIN ADRESSES NON STRUCT., 0 SI NON FIXEE
           05 PRM-FIN-ADR-NS       PIC 9(8).
      *    017-019 JOURS DE CONSERVATION DES MSGID (RG-02)
           05 PRM-DUREE-MSG        PIC 9(3).
      *    020-022 JOURS DE RECHERCHE DES DOUBLONS (RG-14)
           05 PRM-DUREE-DOUBLON    PIC 9(3).
      *    023-025 JOURS MAXI D'ENTREPOSAGE (RG-16)
           05 PRM-HORIZON          PIC 9(3).
           05 FILLER               PIC X(55).
