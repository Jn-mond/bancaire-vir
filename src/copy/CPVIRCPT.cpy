      *----------------------------------------------------------------
      * CPVIRCPT - ENREGISTREMENT DE 150 OCTETS
      * GENERE PAR python -m virsepa.enregistrements : NE PAS MODIFIER
      * POSITIONS : DOSSIER DE SPECIFICATIONS, SECTION 7
      *----------------------------------------------------------------
       01  VIRCPT-ENR.
      *    001-034 CLE, FICHIER TRIE PAR IBAN CROISSANT
           05 CPT-IBAN             PIC X(34).
      *    035-035 O OUVERT, C CLOS, B BLOQUE
           05 CPT-STATUT           PIC X(1).
      *    036-051 SOLDE EN EUROS
           05 CPT-SOLDE            PIC S9(13)V9(2)
                                SIGN LEADING SEPARATE.
      *    052-066 DECOUVERT AUTORISE
           05 CPT-DECOUVERT        PIC 9(13)V9(2).
           05 CPT-TITULAIRE        PIC X(70).
           05 FILLER               PIC X(14).
