      *----------------------------------------------------------------*
      * CPVIRCAR - PARAMETRES D'APPEL DU SOUS-PROGRAMME SPVIRCAR
      * BANCAIRE-VIR - JEU DE CARACTERES LATIN EPC (RG-12)
      *----------------------------------------------------------------*
       01  VCR-PARMS.
      *    L = TEXTE LIBRE (NOM, MOTIF)
      *    I = REFERENCE OU IDENTIFIANT (MSGID, PMTINFID, ENDTOENDID)
           05 VCR-TYPE              PIC X(1).
              88 VCR-LIBRE                  VALUE 'L'.
              88 VCR-IDENTIFIANT            VALUE 'I'.
      *    TEXTE CADRE A GAUCHE ; LES BLANCS DE FIN SONT DU REMPLISSAGE
           05 VCR-TEXTE             PIC X(140).
      *    COMPTE RENDU : 00 = TEXTE CONFORME
           05 VCR-RC                PIC 9(2).
              88 VCR-OK                     VALUE 00.
              88 VCR-HORS-JEU               VALUE 21.
              88 VCR-BARRE-BORD             VALUE 22.
              88 VCR-DOUBLE-BARRE           VALUE 23.
              88 VCR-TYPE-INCONNU           VALUE 24.
      *    POSITION DU PREMIER CARACTERE EN CAUSE (0 SI SANS OBJET)
           05 VCR-POSITION          PIC 9(3).
           05 VCR-CODE-ISO          PIC X(4).
           05 VCR-LIBELLE           PIC X(40).
