# ResolvIT

Assistant intelligent de diagnostic informatique et de gestion des incidents.

| | |
|---|---|
| **Étudiantes** | KHIAR Doha, EL ABBASSI Nadya |
| **Version du sujet** | V4 |
| **Module** | Applications avancées de l'Intelligence Artificielle (Pr. Habib Ayad) |
| **Formation** | Cycle ingénieur en informatique, 3ACINFO, Université Mundiapolis, 2026/2027 |

## Description

ResolvIT guide un utilisateur non spécialiste du symptôme à la résolution. Un agent interroge une base de connaissances technique (RAG), consulte le parc et les incidents en cours par un serveur MCP, évalue une priorité et, si la procédure échoue, prépare un ticket complet que l'utilisateur confirme avant sa création.

## Fonctionnalités réalisées

Cocher au fur et à mesure.

**Métier**
- [ ] Consulter ses équipements, ses logiciels et l'état des services
- [ ] Suivre un diagnostic guidé pour un problème courant
- [ ] Rechercher les incidents en cours par service, site ou période
- [ ] Estimer la priorité d'un incident et son délai cible de résolution
- [ ] Créer un ticket rattaché à un équipement ou à un service
- [ ] Suivre, compléter, clôturer ou rouvrir un ticket
- [ ] Affecter un ticket et consigner une intervention (technicien)
- [ ] Visualiser le volume des tickets par catégorie, priorité et statut

**Intelligence artificielle**
- [ ] Reformuler un symptôme imprécis et poser des questions ciblées
- [ ] Proposer les étapes d'une procédure en citant sa référence et sa version
- [ ] Adapter les étapes au système d'exploitation et à l'équipement
- [ ] Transformer une conversation de dépannage en ticket structuré
- [ ] Rapprocher un symptôme d'un incident déjà déclaré

## Technologies

Choix proposés, à confirmer :

| Partie | Technologie |
|---|---|
| Frontend | React |
| Backend | FastAPI (documentation Swagger/OpenAPI incluse) |
| Agent et RAG | LangChain, ChromaDB |
| Serveur MCP | FastMCP |
| Base de données | SQLite |
| Modèle de langage | À choisir, compatible Tool Calling |

## Architecture générale

```mermaid
flowchart LR
    U[Utilisateur] --> F[Frontend]
    F -->|API REST| B[Backend]
    B --> A[Agent LangChain]
    A --> R[RAG]
    R --> V[(Base vectorielle)]
    A --> C[Client MCP]
    C --> M[Serveur MCP]
    M --> D[(Base de données)]
    B --> D
    A --> L[Modèle de langage]
```

| Dossier | Contenu |
|---|---|
| `frontend/` | Interface utilisateur |
| `backend/` | API REST, authentification, règles de gestion |
| `ai/` | Agent, prompts, pipeline RAG, client MCP |
| `ai/corpus/` | Documents de la base de connaissances (10 au minimum) |
| `mcp_server/` | Serveur MCP et ses outils |
| `data/` | Scripts de création de la base et jeu de démonstration |
| `docs/` | Mini-rapport, schémas, captures d'écran |
| `tests/` | Tests |

## Captures d'écran

À compléter (`docs/captures/`).

## Installation

### Prérequis

Python 3.10 ou plus récent, Node.js 22 ou plus récent.

### Étapes

```bash
git clone https://github.com/dohakhiar/3ACINFO-IA-V4-KHIAR-DOHA-EL-ABBASSI-NADYA.git
cd 3ACINFO-IA-V4-KHIAR-DOHA-EL-ABBASSI-NADYA
```

```bash
python -m pip install -r backend/requirements.txt -r ai/requirements-rag.txt
cd frontend
npm install
```

### Variables d'environnement

Copier `.env.example` vers `.env`, puis renseigner les valeurs. Le fichier `.env` ne doit jamais être ajouté au dépôt.

`JWT_SECRET` est obligatoire pour la connexion (32 caractères au minimum) :

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Initialisation de la base

```bash
python data/init_db.py
```

Aucune dépendance n'est nécessaire pour cette étape. Le script crée `resolvit.db` avec le jeu de démonstration. Pour repartir de zéro, ajouter `--reset`. Le schéma est décrit dans [`docs/base-de-donnees.md`](docs/base-de-donnees.md).

Tests :

```bash
python -m pytest tests
```

### Création de l'index vectoriel

En une seule commande, à partir de `ai/corpus/` :

```bash
python -m ai.pipeline
```

L'écran Documents lance la même mise à jour (`POST /api/documents/reindexation`). Les étapes peuvent aussi être lancées séparément.

Les embeddings des fragments sont générés depuis `data/metadata/` avec :

```bash
python -m pip install -r ai/requirements-rag.txt
python -m ai.embeddings
```

Les vecteurs JSON sont enregistrés dans `data/embeddings/`. Le modèle
multilingue utilisé est `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.

La base vectorielle ChromaDB persistante est créée avec :

```bash
python -m ai.indexation
```

Les données sont enregistrées dans `data/chroma/`, avec la collection
`resolvit_corpus`.

La recherche sémantique peut être testée avec :

```bash
python -c "from ai.recherche import rechercher; print(rechercher('VPN ne se connecte plus', systeme='Windows 11', k=4))"
```

Le contexte envoyé au modèle peut être préparé avec :

```bash
python -c "from ai.contexte import preparer_contexte_recherche; print(preparer_contexte_recherche('VPN ne se connecte plus', systeme='Windows 11', k=4))"
```

Le pipeline coordonné est accessible depuis `ai.rag` :

```bash
python -c "from ai.rag import repondre_avec_contexte; print(repondre_avec_contexte('VPN ne se connecte plus', systeme='Windows 11', k=4))"
```

## Lancement

1. Serveur MCP, depuis la racine : `python -m mcp_server.serveur` (essai sans IA : `python -m mcp_server.essai`)
2. Backend, depuis la racine : `python -m uvicorn backend.main:app --reload` (API : http://127.0.0.1:8000/docs)
3. Frontend, depuis `frontend/` : `npm run dev` (http://localhost:5173)

### Comptes de démonstration (fictifs)

| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Utilisateur | `imane.tazi@resolvit.example` | `Demo2026!` |
| Utilisateur | `reda.alaoui@resolvit.example` | `Demo2026!` |
| Utilisateur | `lina.berrada@resolvit.example` | `Demo2026!` |
| Technicien | `hamza.rami@resolvit.example` | `Demo2026!` |
| Administrateur du support | `samir.zerouali@resolvit.example` | `Demo2026!` |

## Liens

- Mini-rapport (PDF) : à compléter
- Vidéo démonstrative : à compléter

Toutes les données (utilisateurs, machines, adresses IP, tickets) sont fictives.
