"""Stockage persistant des embeddings dans une base vectorielle ChromaDB."""

import hashlib
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
COLLECTION_PAR_DEFAUT = "resolvit_corpus"


def charger_client(dossier_chroma):
    """Crée un client ChromaDB persistant."""
    try:
        import chromadb
    except ImportError as erreur:
        raise RuntimeError(
            "Installez les dépendances avec "
            "python -m pip install -r ai/requirements-rag.txt"
        ) from erreur
    return chromadb.PersistentClient(path=str(dossier_chroma))


def identifiant_fragment(source, numero):
    """Crée un identifiant stable et unique pour un fragment."""
    valeur = f"{source}\0{numero}".encode("utf-8")
    return hashlib.sha256(valeur).hexdigest()


def nettoyer_metadonnees(fragment):
    """Conserve les métadonnées compatibles avec ChromaDB."""
    clefs = (
        "source",
        "titre",
        "reference",
        "format",
        "type",
        "categorie",
        "version",
        "systeme",
        "etape",
        "obsolete",
        "numero",
    )
    return {
        cle: fragment[cle]
        for cle in clefs
        if cle in fragment and fragment[cle] is not None
    }


def indexer_embeddings(
    dossier_entree,
    dossier_chroma,
    nom_collection=COLLECTION_PAR_DEFAUT,
    client=None,
):
    """Reconstruit une collection ChromaDB depuis data/embeddings."""
    dossier_entree = Path(dossier_entree)
    dossier_chroma = Path(dossier_chroma)
    if not dossier_entree.is_dir():
        raise FileNotFoundError(
            "Lancer d'abord python -m ai.embeddings"
        )

    fichiers = sorted(dossier_entree.rglob("*.json"))
    if not fichiers:
        raise RuntimeError("Aucun fichier d'embeddings trouvé.")

    client = client or charger_client(dossier_chroma)
    client.get_or_create_collection(nom_collection)
    client.delete_collection(nom_collection)
    collection = client.create_collection(
        nom_collection,
        metadata={"hnsw:space": "cosine"},
    )

    ids = []
    embeddings = []
    documents = []
    metadonnees = []
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        for fragment in contenu["fragments"]:
            ids.append(
                identifiant_fragment(
                    fragment["source"],
                    fragment["numero"],
                )
            )
            embeddings.append(fragment["embedding"])
            documents.append(fragment["texte"])
            metadonnees.append(nettoyer_metadonnees(fragment))

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadonnees,
    )
    return len(fichiers), len(ids)


def sauvegarder_index(
    client=None,
    nom_collection=COLLECTION_PAR_DEFAUT,
):
    """Reconstruit l'index persistent du corpus."""
    return indexer_embeddings(
        RACINE / "data" / "embeddings",
        RACINE / "data" / "chroma",
        nom_collection=nom_collection,
        client=client,
    )


if __name__ == "__main__":
    documents, fragments = sauvegarder_index()
    print(
        f"{documents} documents et {fragments} fragments "
        "indexés dans data/chroma/"
    )
