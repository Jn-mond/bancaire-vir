# ADR 0010 — Remises retenues dès leur réception (RG-02)

- Date : 23/12/2026
- Statut : accepté ; complète l'ADR 0006 (RG-02), lève une limite des ADR 0007 et 0008 ; `VIRRCU` complété par l'ADR 0012

## Contexte

RG-02 veut un `MsgId` unique par émetteur sur 30 jours, l'émetteur étant le compte débité du premier lot (ADR 0006). VIRCTL ne connaissait que les virements parvenus jusqu'à lui, d'où deux défauts :

1. Une remise rejetée en entier par l'adaptateur (RG-03, RG-22) n'était pas retenue. Un renvoi sous le même `MsgId` passait pour une remise nouvelle.
2. Si le **premier lot** était écarté à l'entrée, l'émetteur retenu était le compte du lot suivant. Une fois ce premier lot corrigé, le renvoi portait un autre émetteur : la remise n'était pas reconnue et le second lot pouvait être payé deux fois. RG-14 ne l'empêchait que si le client gardait les mêmes `EndToEndId`, montants et comptes.

## Décisions

1. **L'adaptateur transmet la remise reçue à VIRCTL** dans un nouveau fichier de travail, `VIRRCU` (80 octets) : `MsgId` et compte débité du premier lot reçu, même rejeté. RG-02 reste jugée par le moteur COBOL.
2. **VIRCTL retient la remise avant de lire les virements.** Il refuse (code retour 12) un second enregistrement dans `VIRRCU`, un émetteur vide, ou un virement du jour dont la remise n'y figure pas.
3. **Un fichier rejeté par RG-01 n'est pas retenu.** Illisible ou hors schéma, il n'est pas une remise et ses identifiants ne sont pas sûrs. Le client peut le corriger et le renvoyer sous le même `MsgId`. Rien n'ayant été débité, il n'y a pas de risque de double paiement.
4. **Une remise rejetée en entier doit être renvoyée sous un nouveau `MsgId`.** Sinon elle est rejetée AM05.

`VIRMSG` garde son format : aucune reprise de données n'est nécessaire.

## Conséquences

- Le contrôle de RG-03 et de RG-22 a lieu avant celui de RG-02. Une remise renvoyée sans correction reçoit donc le même motif que la première fois, et non AM05.
- Les remises retenues par une version antérieure gardent l'émetteur inscrit alors. Le défaut 2 peut donc subsister pour elles pendant 30 jours.

## Preuve

`tests/python/test_remises_recues.py`. Sur les dix cas, huit échouent avec l'ancien code, dont le double paiement du défaut 2. Les deux autres fixent la décision 3.
