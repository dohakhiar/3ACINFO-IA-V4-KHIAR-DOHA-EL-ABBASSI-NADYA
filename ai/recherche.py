"""Recherche sémantique dans la base vectorielle ChromaDB."""

from functools import lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
COLLECTION_PAR_DEFAUT = "resolvit_corpus"
MODELE_PAR_DEFAUT = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEUIL_DISTANCE_COSINUS = 0.55


@lru_cache(maxsize=1)
def charger_encodeur(nom_modele=MODELE_PAR_DEFAUT):
    """Charge le modèle d'embeddings une seule fois, puis le réutilise."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as erreur:
        raise RuntimeError(
            "Installez les dépendances avec "
            "python -m pip install -r ai/requirements-rag.txt"
        ) from erreur
    return SentenceTransformer(nom_modele)


def charger_collection(dossier_chroma, nom_collection=COLLECTION_PAR_DEFAUT):
    """Ouvre la collection ChromaDB persistante."""
    try:
        import chromadb
    except ImportError as erreur:
        raise RuntimeError(
            "Installez les dépendances avec "
            "python -m pip install -r ai/requirements-rag.txt"
        ) from erreur
    client = chromadb.PersistentClient(path=str(dossier_chroma))
    return client.get_collection(nom_collection)


def formater_resultat(document, metadonnees):
    """Convertit un passage ChromaDB au format du contrat RAG."""
    return {
        "texte": document,
        "titre": metadonnees.get("titre"),
        "reference": metadonnees.get("reference"),
        "version": metadonnees.get("version"),
        "etape": metadonnees.get("etape"),
        "systeme": metadonnees.get("systeme"),
    }


def rechercher_semantique(
    question,
    systeme=None,
    k=4,
    dossier_chroma=None,
    nom_collection=COLLECTION_PAR_DEFAUT,
    nom_modele=MODELE_PAR_DEFAUT,
    encodeur=None,
    collection=None,
):
    """Retourne les passages les plus proches de la question."""
    if k < 1:
        return []
    if not question or not question.strip():
        return []

    dossier_chroma = Path(dossier_chroma or RACINE / "data" / "chroma")
    if collection is None and not dossier_chroma.is_dir():
        raise FileNotFoundError(
            "Lancer d'abord python -m ai.indexation"
        )

    encodeur = encodeur or charger_encodeur(nom_modele)
    collection = collection or charger_collection(dossier_chroma, nom_collection)
    nombre = collection.count()
    if nombre == 0:
        return []

    vecteur = encodeur.encode([question], convert_to_numpy=True)[0]
    vecteur = vecteur.tolist() if hasattr(vecteur, "tolist") else list(vecteur)
    resultat = collection.query(
        query_embeddings=[vecteur],
        n_results=nombre,
        include=["documents", "metadatas", "distances"],
    )
    documents = resultat["documents"][0]
    metadonnees = resultat["metadatas"][0]
    distances = resultat["distances"][0]

    passages = []
    for document, metadonnee, distance in zip(
        documents,
        metadonnees,
        distances,
    ):
        if distance > SEUIL_DISTANCE_COSINUS:
            break
        if metadonnee.get("obsolete") is True:
            continue
        if systeme is not None and metadonnee.get("systeme") not in (None, systeme):
            continue
        passages.append(formater_resultat(document, metadonnee))
        if len(passages) == k:
            break
    return passages


def rechercher(question, systeme=None, k=4):
    """Alias compatible avec le contrat de ai.rag.rechercher."""
    return rechercher_semantique(question, systeme=systeme, k=k)
