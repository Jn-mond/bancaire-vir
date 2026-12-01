# Matrice de traçabilité règles ↔ tests

Générée par `tools/tracabilite.py` le 02/12/2026.

| Règle | Libellé | Lot | Statut | COBOL | Propriétés | Gherkin |
| --- | --- | --- | --- | --- | --- | --- |
| RG-01 | Fichier conforme au schéma XSD pain.001.001.09 | 2 | livree | — | test_remise.py | rg01_rg03_remise.feature |
| RG-02 | MsgId unique pour le client sur 30 jours | 3 | a_faire | — | — | — |
| RG-03 | NbOfTxs et CtrlSum cohérents avec le lot | 2 | livree | — | test_remise.py | rg01_rg03_remise.feature |
| RG-04 | PmtMtd TRF, SvcLvl SEPA, ChrgBr SLEV (assuré par le schéma EPC) | 2 | livree | — | test_remise.py | — |
| RG-05 | Devise EUR uniquement | 3 | a_faire | — | test_remise.py | — |
| RG-06 | Montant de 0,01 à 999 999 999,99 euros, deux décimales au plus | 1 | livree | VIRMNUT.cbl | test_controles_proprietes.py, test_remise.py | rg01_rg03_remise.feature, rg06_montant.feature |
| RG-07 | IBAN du bénéficiaire valide (registre, structure, clé MOD 97-10) | 1 | livree | VIRIBUT.cbl | test_viriban_proprietes.py | rg07_rg08_iban.feature |
| RG-08 | IBAN du donneur d'ordre valide et tenu par la banque | 1-3 | en_cours | VIRIBUT.cbl | test_viriban_proprietes.py | rg07_rg08_iban.feature |
| RG-09 | Compte du donneur d'ordre ouvert et non bloqué | 3 | a_faire | — | — | — |
| RG-10 | BIC de 8 ou 11 caractères au format ISO 9362 | 1 | livree | VIRBCUT.cbl | test_controles_proprietes.py, test_remise.py | rg10_bic.feature |
| RG-11 | Noms présents, 70 caractères au plus (assuré par le schéma EPC) | 2 | livree | — | test_remise.py | — |
| RG-12 | Jeu de caractères latin et règles du caractère / | 1 | livree | VIRCRUT.cbl | test_controles_proprietes.py | rg12_caracteres.feature |
| RG-13 | EndToEndId et motif non structuré (assuré par le schéma EPC) | 2 | livree | — | test_remise.py | — |
| RG-14 | Pas de doublon de transaction sur 30 jours | 3 | a_faire | — | — | — |
| RG-15 | Provision suffisante | 3 | a_faire | — | — | — |
| RG-16 | Date d'exécution et jours ouvrables | 3 | a_faire | — | — | — |
| RG-17 | Adresse structurée ou hybride, non structurée jusqu'à date paramétrée | 3 | a_faire | — | — | — |
| RG-18 | Date de règlement et délai d'exécution | 4 | a_faire | — | — | — |
| RG-19 | pain.002 pour les seuls rejets | 4 | a_faire | — | — | — |
| RG-20 | Bouclage des totaux | 3 | a_faire | — | — | — |
| RG-21 | Reprise sans double imputation | 3 | a_faire | — | — | — |
