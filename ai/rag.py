"""Coordination du pipeline RAG."""

from ai.contexte import preparer_contexte
from ai.recherche import rechercher_semantique


def rechercher(question, systeme=None, k=4):
    """Retourne les passages sémantiques au format du contrat RAG."""
    return rechercher_semantique(question, systeme=systeme, k=k)


def repondre_avec_contexte(question, systeme=None, k=4):
    """Recherche les passages puis prépare le contexte et les sources."""
    passages = rechercher(question, systeme=systeme, k=k)
    return preparer_contexte(passages)
