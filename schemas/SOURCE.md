# Schémas XSD utilisés

| Fichier | Message | Origine | Usage dans le projet |
| --- | --- | --- | --- |
| `EPC132-08_2025_V1.0_pain.001.001.09.xsd` | Remise du client | EPC, SCT Customer-to-PSP Implementation Guidelines 2025 v1.0 | Validation à la réception (RG-01), lot 2 |
| `EPC132-08_2025_V1.0_pain.002.001.10.xsd` | Compte rendu au client | Idem | Validation du compte rendu de rejets, lot 4 |
| `EPC115-06_2025_V1.0_pacs.008.001.08.xsd` | Virement interbancaire | EPC, SCT Inter-PSP Implementation Guidelines 2025 v1.0 | Validation du message vers la compensation, lot 4 |

Téléchargés le 02/12/2026 sur europeanpaymentscouncil.eu, rubrique Document download des pages des deux guides.

L'EPC précise que ces XSD ne sont pas destinés à la production : ils traduisent les règles des guides en sous-ensembles de validation technique. C'est précisément l'usage qu'en fait ce projet de démonstration. Voir l'ADR 0004.
