# Base de données

SQLite, créée par `data/init_db.py` à partir de `data/schema.sql`.

```mermaid
erDiagram
    sites ||--o{ utilisateurs : heberge
    sites ||--o{ equipements : heberge
    utilisateurs |o--o{ equipements : utilise
    equipements ||--o{ equipement_logiciels : contient
    logiciels ||--o{ equipement_logiciels : "installe sur"
    services ||--o{ incidents : subit
    sites |o--o{ incidents : "touche par"
    services ||--o{ tickets : concerne
    categories ||--o{ tickets : classe
    equipements |o--o{ tickets : concerne
    incidents |o--o{ tickets : regroupe
    utilisateurs ||--o{ tickets : demande
    utilisateurs |o--o{ tickets : traite
    statuts ||--o{ tickets : qualifie
    statuts ||--o{ transitions_statut : autorise
    priorites ||--o{ tickets : fixe
    priorites ||--o{ matrice_priorite : compose
    tickets ||--o{ interventions : historise
    utilisateurs ||--o{ interventions : redige
    utilisateurs ||--o{ conversations : ouvre
    conversations ||--o{ messages : contient
    utilisateurs |o--o{ documents : ajoute
    categories |o--o{ documents : classe
    utilisateurs ||--o{ journal_agent : declenche
    conversations |o--o{ journal_agent : origine
```

## Choix de conception

- **Incident et ticket sont séparés.** Un incident (`PAN-204`) est la panne d'un service ; un ticket (`INC-1042`) est la demande d'une personne. Plusieurs tickets peuvent être rattachés au même incident, ce qui évite les doublons.
- **L'état d'un service n'est pas stocké.** La vue `etat_services` le déduit des incidents en cours, il ne peut donc pas les contredire.
- **Les numéros sont calculés à partir de l'identifiant.** Il ne peut pas y avoir deux tickets avec le même numéro.
- **Trois règles sont protégées dans la base**, pour s'appliquer aussi bien à l'API qu'au serveur MCP : les transitions de statut autorisées, le délai de réouverture, et l'obligation que l'équipement soit partagé ou attribué au demandeur.
- **Les dates de résolution et de clôture sont remplies automatiquement** quand le statut change.

## Priorité

Impact, urgence et criticité du service sont notés de 1 à 3, puis additionnés. Les 27 combinaisons sont dans `matrice_priorite`.

| Total | Priorité | Délai cible |
|---|---|---|
| 8 ou 9 | P1 Critique | 4 h |
| 6 ou 7 | P2 Élevée | 8 h |
| 4 ou 5 | P3 Moyenne | 24 h |
| 3 | P4 Faible | 72 h |

## Statuts

| Depuis | Vers |
|---|---|
| Ouvert | En cours, Résolu, Clôturé |
| En cours | Résolu, Clôturé |
| Résolu | Clôturé, Rouvert |
| Clôturé | Rouvert |
| Rouvert | En cours, Résolu, Clôturé |

Un ticket clôturé peut être rouvert pendant 7 jours (`parametres.delai_reouverture_jours`). Au-delà, la base refuse le changement.

## À respecter dans le code

- Exécuter `PRAGMA foreign_keys = ON` à chaque connexion.
- Enregistrer les dates en UTC.
- Vérifier les mots de passe avec la fonction `verifier` de `data/init_db.py`.
- Garder les mêmes valeurs dans le corpus : matrice de priorité, délais et règle de réouverture.

## Données prévues pour les scénarios du sujet

| Scénario | Données |
|---|---|
| Panne de VPN | Imane, poste `PC-001` sous Windows 11, en télétravail ; aucun incident VPN en cours |
| Incident récurrent | Reda, `INC-1042` (Wi-Fi), clôturé 24 h avant la création de la base |
| Hameçonnage | Lina, poste `PC-003` |
| Clôture d'un ticket | Reda, `INC-1038`, en cours |
| Panne déjà déclarée | Messagerie à Casablanca (`PAN-204`), Wi-Fi à Rabat (`PAN-205`) |
| Imprimante du 2e étage | `IMP-002` à Casablanca, en panne |
