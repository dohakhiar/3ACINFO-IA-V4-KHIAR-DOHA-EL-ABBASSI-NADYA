# Répartition du travail (proposition)

| | Doha | Nadya |
|---|---|---|
| **1. Bases** | Schéma de la base, scripts de création et jeu de démonstration | Corpus : 10 documents au minimum, en deux formats |
| **2. Cœur** | Serveur MCP (3 outils) et `evaluer_priorite` | Pipeline RAG : découpage, métadonnées, index, sources citées |
| **3. Application** | Agent LangChain, client MCP, confirmations | Backend : authentification, rôles, tickets, documents |
| **4. Interface** | Assistant : chat, sources, outils appelés | Tableaux de bord, tickets, espace technicien |
| **5. Remise** | Tests de l'agent et du MCP, vidéo | Tests du RAG et de l'API, captures |

À faire ensemble : schéma de la base, format des échanges entre backend et agent, mini-rapport, relecture des pull requests. Chacune doit pouvoir expliquer tout le projet.

## Règles Git

- Une branche par tâche, par exemple `feature/serveur-mcp`.
- Fusion dans `main` par pull request, relue par l'autre.
- Commits courts et réguliers, chacune depuis son compte.
