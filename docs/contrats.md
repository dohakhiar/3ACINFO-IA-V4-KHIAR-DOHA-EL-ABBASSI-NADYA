# Contrats entre les deux parties

Chacune travaille avec une version provisoire de ce que l'autre prépare. Une règle : **le format ci-dessous ne change pas sans l'accord des deux.**

## Qui possède quoi

| Doha | Nadya |
|---|---|
| `mcp_server/` | `ai/corpus/`, `ai/rag.py` et le code du RAG |
| `ai/agent.py` et le client MCP | `backend/auth.py` et les routes hors assistant |
| `backend/chat.py` | `frontend/src/pages/` : Connexion, TableauDeBord, Tickets, Technicien, Documents |
| `frontend/src/pages/Assistant.jsx` | |

Chacune ne modifie que ses fichiers. Fichiers communs, à modifier par petites touches : `backend/main.py`, `frontend/src/App.jsx`, `frontend/src/style.css`, `README.md`.

## 1. Recherche documentaire (Nadya, utilisée par Doha)

```python
from ai.rag import rechercher

rechercher("Mon VPN ne se connecte plus", systeme="Windows 11", k=4)
```

Résultat : une liste, du passage le plus pertinent au moins pertinent. **Liste vide si le corpus ne contient pas la réponse.**

| Clé | Contenu |
|---|---|
| `texte` | Passage du document |
| `titre`, `reference`, `version` | Document cité |
| `etape` | Numéro de l'étape, ou `None` |
| `systeme` | Système concerné, ou `None` si le passage est valable pour tous |

Valeurs de `systeme` : `Windows 11`, `macOS`, `Ubuntu 24.04`, `Android`.

Le RAG réel utilise la recherche sémantique ChromaDB, filtre les documents
obsolètes, adapte les résultats au système demandé et retourne une liste vide
si aucun passage n'est suffisamment proche de la question.

## 2. Utilisateur connecté (Nadya, utilisé par Doha)

```python
from fastapi import Depends
from backend.auth import utilisateur_courant

def ma_route(utilisateur=Depends(utilisateur_courant)): ...
```

Résultat : `{"id", "prenom", "nom", "role", "site_id"}`, avec `role` parmi `utilisateur`, `technicien`, `administrateur`.

La vraie version lit l'en-tête `Authorization: Bearer <jeton>` et répond 401 si le jeton est absent ou invalide. La page de connexion range le jeton dans `localStorage` sous la clé `jeton`.

Version provisoire : toujours Imane. **À remplacer avant la remise.**

## 3. Tickets (base commune)

Le serveur MCP de Doha et l'API de Nadya écrivent dans la même base, sans s'appeler. La base vérifie elle-même les transitions, le délai de réouverture et l'équipement, et remplit les dates de résolution et de clôture. Les deux parties doivent en plus :

- lire la priorité et le délai dans la base, jamais les recalculer :

  ```sql
  SELECT p.code, p.delai_heures
  FROM services s
  JOIN matrice_priorite m ON m.criticite = s.criticite
  JOIN priorites p ON p.code = m.priorite
  WHERE s.id = ? AND m.impact = ? AND m.urgence = ?;
  ```

- ajouter une ligne dans `interventions` à chaque changement ;
- ne montrer à un utilisateur que ses propres tickets.

## Assemblage final

1. Fusionner les deux branches : `ai/rag.py` et `backend/auth.py` remplacent les versions provisoires.
2. Rejouer ensemble les trois scénarios du sujet et les dix requêtes d'exemple.
3. Vérifier qu'un utilisateur ne peut pas lire les tickets d'un autre, y compris par l'assistant.
