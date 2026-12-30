"""Documentation donnée à l'agent : des procédures entières, avec les étapes dans l'ordre."""

from ai.contexte import preparer_contexte
from ai.recherche import RACINE, charger_collection, formater_resultat, rechercher

DOCUMENTS_MAX = 2


def lire_documentation(question, systeme=None):
    """Trouve les documents qui répondent, puis les lit en entier."""
    passages = rechercher(question, systeme=systeme)
    documents = list(dict.fromkeys((p["reference"], p["version"]) for p in passages))
    if not documents:
        return preparer_contexte([])

    collection = charger_collection(RACINE / "data" / "chroma")
    complets = []
    for reference, version in documents[:DOCUMENTS_MAX]:
        trouves = collection.get(where={"$and": [{"reference": reference}, {"version": version}]})
        fragments = [formater_resultat(texte, meta)
                     for texte, meta in zip(trouves["documents"], trouves["metadatas"])]
        complets += sorted(fragments, key=lambda fragment: fragment["etape"] or 0)
    return preparer_contexte(complets)