# Matrice de traçabilité règles ↔ tests

Générée par `tools/tracabilite.py` le 23/12/2026.

| Règle | Libellé | Lot | Statut | COBOL | Propriétés | Gherkin |
| --- | --- | --- | --- | --- | --- | --- |
| RG-01 | Fichier conforme au schéma XSD pain.001.001.09 | 2 | livree | — | test_reception.py, test_remise.py, test_remises_recues.py, test_sorties.py, test_zero_erreur.py | rg01_rg03_remise.feature |
| RG-02 | MsgId unique pour le client sur 30 jours | 3 | livree | — | test_chaine.py, test_conservation.py, test_reception.py, test_remises_recues.py, test_sorties.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-03 | NbOfTxs et CtrlSum cohérents avec le lot | 2 | livree | — | test_reception.py, test_remise.py, test_remises_recues.py, test_sorties.py | rg01_rg03_remise.feature |
| RG-04 | PmtMtd TRF, SvcLvl SEPA, ChrgBr SLEV (assuré par le schéma EPC) | 2 | livree | — | test_remise.py | — |
| RG-05 | Devise EUR uniquement | 3 | livree | — | test_chaine.py, test_remise.py | rg_chaine_nuit.feature |
| RG-06 | Montant de 0,01 à 999 999 999,99 euros, deux décimales au plus | 1 | livree | UTVIRMNT.cbl | test_controles_proprietes.py, test_remise.py | rg01_rg03_remise.feature, rg06_montant.feature |
| RG-07 | IBAN du bénéficiaire valide (registre, structure, clé MOD 97-10) | 1 | livree | UTVIRIBA.cbl | test_chaine.py, test_iban_proprietes.py, test_zero_erreur.py | rg07_rg08_iban.feature |
| RG-08 | IBAN du donneur d'ordre valide et tenu par la banque | 1 et 3 | livree | UTVIRIBA.cbl | test_chaine.py, test_iban_proprietes.py | rg07_rg08_iban.feature |
| RG-09 | Compte du donneur d'ordre ouvert et non bloqué | 3 | livree | — | test_chaine.py | rg_chaine_nuit.feature |
| RG-10 | BIC de 8 ou 11 caractères au format ISO 9362 | 1 | livree | UTVIRBIC.cbl | test_controles_proprietes.py, test_remise.py | rg10_bic.feature |
| RG-11 | Noms présents, 70 caractères au plus (assuré par le schéma EPC) | 2 | livree | — | test_remise.py | — |
| RG-12 | Jeu de caractères latin et règles du caractère / | 1 | livree | UTVIRCAR.cbl | test_adresses.py, test_chaine.py, test_controles_proprietes.py, test_enregistrements.py, test_reception.py, test_zero_erreur.py | rg12_caracteres.feature |
| RG-13 | EndToEndId et motif non structuré (assuré par le schéma EPC) | 2 | livree | — | test_reception.py, test_remise.py | — |
| RG-14 | Pas de doublon de transaction sur 30 jours | 3 | livree | — | test_chaine.py, test_conservation.py, test_purge.py, test_reception.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-15 | Provision suffisante | 3 | livree | — | test_chaine.py, test_conservation.py, test_reception.py, test_sorties.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-16 | Date d'exécution, jours ouvrables T2 et horizon d'entreposage | 3 | livree | UTVIRDAT.cbl | test_calendrier.py, test_chaine.py, test_conservation.py, test_controles_proprietes.py, test_purge.py, test_reception.py, test_sorties.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-17 | Adresse structurée ou hybride, non structurée jusqu'à date paramétrée | 3 | livree | — | test_chaine.py | — |
| RG-18 | Date de règlement et délai d'exécution | 4 | livree | — | test_adresses.py, test_reception.py, test_sorties.py, test_zero_erreur.py | rg18_rg19_sorties.feature |
| RG-19 | pain.002 pour les seuls rejets | 4 | livree | — | test_reception.py, test_sorties.py, test_zero_erreur.py | rg18_rg19_sorties.feature |
| RG-20 | Bouclage des totaux | 3 | livree | — | test_chaine.py, test_conservation.py, test_purge.py, test_reception.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-21 | Reprise sans double imputation | 3 | livree | — | test_adresses.py, test_chaine.py, test_conservation.py, test_purge.py, test_reception.py, test_remises_recues.py, test_sorties.py, test_zero_erreur.py | rg_chaine_nuit.feature |
| RG-22 | BIC de la banque du bénéficiaire déductible de l'IBAN (IBAN seul) | 4 | livree | — | test_annuaire.py, test_remise.py, test_remises_recues.py, test_sorties.py, test_zero_erreur.py | rg18_rg19_sorties.feature |
