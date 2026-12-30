<div align="center">

<img src="frontend/public/logo.png" alt="Logo ResolvIT" width="120">

# ResolvIT

**Assistant intelligent de diagnostic informatique et de gestion des incidents**

[Démarrage rapide](#démarrage-rapide) · [Utilisation](#utilisation) · [Architecture](#architecture) · [Tests](#tests) · [Problèmes courants](#problèmes-courants)

</div>

---

ResolvIT guide un utilisateur non spécialiste du symptôme à la résolution. L'utilisateur décrit sa panne avec ses mots. Un agent vérifie si l'incident est déjà connu, donne les étapes d'une procédure officielle avec sa source, puis prépare un ticket si la procédure échoue. **Rien n'est enregistré sans l'accord de l'utilisateur.**

| | |
|---|---|
| **Étudiantes** | KHIAR Doha, EL ABBASSI Nadya |
| **Version du sujet** | V4 |
| **Module** | Applications avancées de l'Intelligence Artificielle (Pr. Habib Ayad) |
| **Formation** | Cycle ingénieur en informatique, 3ACINFO, Université Mundiapolis, 2026/2027 |

## Aperçu

| Diagnostic guidé, avec la source | Confirmation avant toute écriture |
|---|---|
| ![Une étape de la procédure VPN et sa source](docs/captures/assistant.png) | ![La carte de confirmation d'un ticket](docs/captures/confirmation.png) |

| Suivi des tickets | Journal de l'agent |
|---|---|
| ![La liste des tickets](docs/captures/tickets.png) | ![Les opérations de l'agent](docs/captures/journal.png) |

| Tableau de bord | Administration |
|---|---|
| ![Le tableau de bord d'une utilisatrice](docs/captures/tableau-de-bord.png) | ![La gestion des comptes, du parc et des services](docs/captures/administration.png) |

## Démarrage rapide

### Prérequis

| Outil | Version | Vérifier avec |
|---|---|---|
| Python | 3.10 ou plus récent | `python --version` |
| Node.js | 22.12 ou plus récent | `node --version` |
| Git | toute version récente | `git --version` |
| Clé d'API Groq | gratuite | à créer sur [console.groq.com/keys](https://console.groq.com/keys) |

### Installation (une seule fois)

**1. Récupérer le projet**

```bash
git clone https://github.com/dohakhiar/3ACINFO-IA-V4-KHIAR-DOHA-EL-ABBASSI-NADYA.git
cd 3ACINFO-IA-V4-KHIAR-DOHA-EL-ABBASSI-NADYA
```

**2. Installer les dépendances Python**

```bash
python -m pip install -r backend/requirements.txt -r ai/requirements-rag.txt -r ai/requirements-agent.txt -r mcp_server/requirements.txt
```

**3. Installer l'interface**

```bash
cd frontend
npm install
cd ..
```

**4. Créer le fichier de configuration**

Sous Windows (PowerShell) :

```powershell
Copy-Item .env.example .env
```

Sous macOS ou Linux :

```bash
cp .env.example .env
```

Ouvrir ensuite `.env` et remplir ces trois valeurs. Les autres peuvent rester telles quelles.

| Variable | Valeur |
|---|---|
| `LLM_API_KEY` | La clé d'API Groq |
| `JWT_SECRET` | Une valeur aléatoire, créée avec la commande ci-dessous |
| `MCP_CLE` | Une autre valeur aléatoire, créée avec la même commande |

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

> Le fichier `.env` contient des secrets. Il est ignoré par Git et ne doit jamais être partagé.

**5. Créer la base de données**

```bash
python data/init_db.py
```

**6. Créer l'index des documents**

```bash
python -m ai.pipeline
```

La première fois, le modèle de recherche est téléchargé (environ 500 Mo). Résultat attendu : `14 documents et 56 fragments indexés`.

### Démarrage (à chaque utilisation)

Ouvrir **trois terminaux** à la racine du projet et les laisser ouverts.

| Ordre | Terminal | Commande |
|---|---|---|
| 1 | Serveur MCP | `python -m mcp_server.serveur` |
| 2 | Backend | `python -m uvicorn backend.main:app` |
| 3 | Interface | `cd frontend` puis `npm run dev` |

Ouvrir enfin **http://localhost:5173** et se connecter avec un compte de démonstration.

Pour arrêter l'application, faire `Ctrl+C` dans chaque terminal.

### Comptes de démonstration

Tous les comptes sont fictifs et ont le même mot de passe : `Demo2026!`

| Rôle | Identifiant |
|---|---|
| Utilisateur | `imane.tazi@resolvit.example` |
| Utilisateur | `reda.alaoui@resolvit.example` |
| Utilisateur | `lina.berrada@resolvit.example` |
| Technicien | `hamza.rami@resolvit.example` |
| Administrateur | `samir.zerouali@resolvit.example` |

## Utilisation

Pour vérifier que tout fonctionne, se connecter avec le compte d'Imane, ouvrir **Assistant** et écrire :

1. `Mon VPN ne se connecte plus et j'ai une réunion dans une heure.` L'assistant cherche une panne connue et pose une question.
2. `Erreur délai d'attente dépassé, depuis ce matin.` Il donne la première étape de la procédure, avec sa source.
3. `Ça ne marche toujours pas, créez un ticket.` Il affiche un brouillon à confirmer, modifier ou refuser.

Autres exemples :

| Compte | Question | Ce qui est utilisé |
|---|---|---|
| Imane | Quelles règles un mot de passe doit-il respecter ? | Documentation |
| Reda | Où en est mon ticket INC-1042 ? | Serveur MCP |
| Reda | Clôture mon ticket INC-1038, le problème est résolu. | Serveur MCP et confirmation |
| Imane | Comment réparer la carte mère de mon poste ? | Aucune procédure : l'assistant le dit et propose un ticket |

Pour remplir l'écran **Documents**, se connecter avec le compte de Samir et cliquer sur **Mettre à jour l'index**.

## Fonctionnalités

**Utilisateur**
- Consulter ses équipements, l'état des services et les incidents en cours
- Suivre un diagnostic guidé et obtenir une réponse avec ses sources
- Créer, compléter, clôturer ou rouvrir un ticket, avec une priorité et une échéance calculées

**Technicien**
- Traiter la file des tickets, triée par priorité et par échéance
- Affecter un ticket et consigner une intervention
- Importer une procédure dans la base de connaissances

**Administrateur**
- Gérer les comptes, le parc et les services
- Suivre le volume des tickets par catégorie, priorité et statut
- Gérer les documents et l'index de recherche
- Consulter le journal des opérations de l'agent

**Sécurité**
- Confirmation obligatoire avant toute écriture par l'agent
- Identité lue dans la session, jamais choisie par le modèle
- Tickets et conversations accessibles seulement aux personnes autorisées
- Contenu des documents traité comme une donnée, jamais comme une instruction

## Architecture

```mermaid
flowchart LR
    U[Utilisateur] --> F[Interface React]
    F -->|API REST| B[Backend FastAPI]
    B --> A[Agent LangChain]
    A --> L[Modèle de langage]
    A --> R[RAG]
    R --> V[(ChromaDB)]
    A -->|Client MCP| M[Serveur MCP]
    M --> D[(SQLite)]
    B --> D
```

L'agent n'accède jamais directement aux tickets : il passe par le serveur MCP, qui contrôle les droits et les données.

| Partie | Technologies |
|---|---|
| Interface | React, Vite |
| Backend | FastAPI, authentification JWT |
| Agent | LangChain, LangGraph |
| Modèle de langage | `openai/gpt-oss-120b` par Groq, modifiable dans `.env` |
| RAG | ChromaDB, Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`) |
| Serveur MCP | FastMCP, transport Streamable HTTP |
| Base de données | SQLite |

### Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `frontend/` | Interface utilisateur |
| `backend/` | API REST, authentification et règles de gestion |
| `ai/` | Agent, prompts et pipeline RAG |
| `ai/corpus/` | Documents de la base de connaissances |
| `mcp_server/` | Serveur MCP, ses outils et le client MCP |
| `data/` | Création de la base et jeu de démonstration |
| `docs/` | Documentation et captures d'écran |
| `tests/` | Tests automatiques |

### Documentation

- API (Swagger), quand le backend est lancé : http://127.0.0.1:8000/docs
- [Schéma de la base de données](docs/base-de-donnees.md)
- [Contrats entre les composants](docs/contrats.md)
- [Répartition du travail](docs/repartition.md)

## Tests

```bash
python -m pytest tests
```

L'index des documents doit être créé avant. Les tests de l'agent utilisent un faux modèle : ils n'ont pas besoin de clé d'API.

## Commandes utiles

| Besoin | Commande |
|---|---|
| Remettre la base à zéro (serveurs arrêtés) | `python data/init_db.py --reset` |
| Reconstruire l'index des documents | `python -m ai.pipeline` |
| Essayer le serveur MCP sans IA | `python -m mcp_server.essai` |
| Parler à l'agent dans le terminal | `python -m ai.essai_agent` |

## Problèmes courants

| Message ou symptôme | Solution |
|---|---|
| « L'assistant est indisponible » | Vérifier que le serveur MCP est lancé et que `LLM_API_KEY` est remplie |
| « L'assistant reçoit trop de demandes » | La limite gratuite de Groq est atteinte : attendre une minute |
| « Le serveur ne répond pas » | Lancer le backend dans le deuxième terminal |
| Erreur sur `JWT_SECRET` ou `MCP_CLE` | Remplir ces valeurs dans `.env`, puis relancer les serveurs |
| PowerShell bloque `npm` | Écrire `npm.cmd` à la place de `npm` |
| Le port est déjà utilisé | Fermer l'ancien terminal qui exécute encore le serveur |

## Livrables

- [Mini-rapport (PDF)](docs/mini-rapport.pdf)
- Vidéo démonstrative : à venir

---

Toutes les données (utilisateurs, machines, adresses et tickets) sont fictives.
