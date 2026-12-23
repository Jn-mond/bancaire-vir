# language: fr
# Source : dossier de spécifications BANCAIRE-VIR, section 5, RG-01 et RG-03.
# R2 EPC132-08 (schéma XSD 2025) ; R3 EPC135-18 (FF01) ; R10 (AM16, AM17, AM19, AM20).
Fonctionnalité: Réception d'une remise de virements SEPA
  La banque accepte une remise pain.001.001.09 conforme au schéma de l'EPC,
  dont le nombre et le total déclarés correspondent au contenu.

  Contexte:
    Étant donné une remise "VIR-2026-12-02-0001" de la SAS MAISON VERDIER ET FILS
    Et un lot "LOT-01" de 2 virements pour 1 339,90 EUR
    Et un lot "LOT-02" de 2 virements pour 4 085,37 EUR

  @RG-01
  Scénario: Remise conforme
    Quand la banque reçoit la remise
    Alors 4 virements sont transmis au moteur de contrôle
    Et aucun rejet n'est produit

  @RG-01
  Scénario: Fichier illisible
    Quand la banque reçoit un fichier qui n'est pas du XML bien formé
    Alors toute la remise est rejetée avec le code "FF01" et la règle "RG-01"

  @RG-01 @RG-06
  Scénario: Montant à trois décimales
    Étant donné que le premier virement du lot "LOT-01" porte un montant de "1250.001"
    Quand la banque reçoit la remise
    Alors toute la remise est rejetée avec le code "FF01" et la règle "RG-01"

  @RG-03
  Scénario: Nombre de virements mal déclaré dans un lot
    Étant donné que le lot "LOT-02" déclare 3 virements
    Quand la banque reçoit la remise
    Alors le lot "LOT-02" est rejeté avec le code "AM20"
    Et 2 virements sont transmis au moteur de contrôle

  @RG-03
  Scénario: Total mal déclaré dans un lot
    Étant donné que le lot "LOT-01" déclare un total de "1339.91"
    Quand la banque reçoit la remise
    Alors le lot "LOT-01" est rejeté avec le code "AM17"
    Et 2 virements sont transmis au moteur de contrôle

  @RG-03
  Scénario: Total mal déclaré dans l'en-tête de la remise
    Étant donné que la remise déclare un total de "5000.00"
    Quand la banque reçoit la remise
    Alors toute la remise est rejetée avec le code "AM16" et la règle "RG-03"
