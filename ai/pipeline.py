"""Mise à jour complète de l'index à partir du corpus : python -m ai.pipeline

Enchaîne extraction, nettoyage, découpage, métadonnées, embeddings et indexation.
Le backend l'appelle quand un document est importé ou retiré.
"""

import json
from pathlib import Path

from ai.chunking import decouper_texte
from ai.embeddings import generer_embeddings
from ai.extraction import extraire_texte
from ai.indexation import indexer_embeddings
from ai.ingestion import CORPUS_PAR_DEFAUT, lister_documents
from ai.metadonnees import enrichir_document
from ai.nettoyage import nettoyer_texte
from ai.recherche import charger_encodeur

DONNEES = Path(__file__).resolve().parent.parent / "data"
ETAPES = ("extracted", "cleaned", "chunks", "metadata", "embeddings")


def ecrire(dossier, source, contenu):
    destination = dossier / f"{source}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps({"source": source, **contenu}, ensure_ascii=False, indent=2), encoding="utf-8")


def reindexer(corpus=CORPUS_PAR_DEFAUT, donnees=DONNEES, encodeur=None):
    """Reconstruit l'index et retourne (nombre de documents, nombre de fragments)."""
    corpus, donnees = Path(corpus), Path(donnees)
    encodeur = encodeur or charger_encodeur()  # en premier : rien n'est modifié si le modèle manque
    sources = {chemin.relative_to(corpus).as_posix(): chemin for chemin in lister_documents(corpus)}

    # Les fichiers intermédiaires d'un document renommé ou supprimé ne doivent plus être indexés.
    for etape in ETAPES:
        for fichier in (donnees / etape).rglob("*.json"):
            if fichier.relative_to(donnees / etape).as_posix().removesuffix(".json") not in sources:
                fichier.unlink()

    for source, chemin in sources.items():
        texte = extraire_texte(chemin)
        propre = nettoyer_texte(texte)
        fragments = decouper_texte(propre)
        ecrire(donnees / "extracted", source, {"texte": texte})
        ecrire(donnees / "cleaned", source, {"texte": propre})
        ecrire(donnees / "chunks", source, {"fragments": fragments})
        ecrire(donnees / "metadata", source, {"fragments": enrichir_document(source, fragments)})

    generer_embeddings(donnees / "metadata", donnees / "embeddings", encodeur=encodeur)
    return indexer_embeddings(donnees / "embeddings", donnees / "chroma")


if __name__ == "__main__":
    documents, fragments = reindexer()
    print(f"{documents} documents et {fragments} fragments indexés dans data/chroma/")
