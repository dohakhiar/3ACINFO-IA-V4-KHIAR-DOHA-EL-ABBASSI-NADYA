"""Préparation du contexte documentaire et des sources citées."""

import re

from ai.recherche import rechercher


def neutraliser(texte):
    """Retire les balises de documentation : un document importé ne peut pas sortir de sa zone."""
    return re.sub(r"<\s*/?\s*documentation\s*>", "", texte, flags=re.IGNORECASE)


def etiquette_source(passage):
    """Crée une clé stable pour dédoublonner les sources."""
    return (
        passage.get("reference"),
        passage.get("version"),
        passage.get("systeme"),
    )


def libelle_source(passage):
    """Construit le libellé lisible d'une source."""
    parties = []
    if passage.get("titre"):
        parties.append(passage["titre"])
    if passage.get("reference"):
        parties.append(passage["reference"])
    if passage.get("version"):
        parties.append(f"v{passage['version']}")
    if passage.get("systeme"):
        parties.append(passage["systeme"])
    return " — ".join(parties) or "Source documentaire"


def preparer_contexte(passages):
    """Transforme les passages RAG en contexte cité et liste de sources."""
    blocs = []
    sources = []
    indices_sources = {}

    for passage in passages:
        texte = passage.get("texte")
        if not isinstance(texte, str) or not texte.strip():
            continue

        cle = etiquette_source(passage)
        if cle not in indices_sources:
            indice = len(sources) + 1
            indices_sources[cle] = indice
            sources.append({
                "numero": indice,
                "titre": passage.get("titre"),
                "reference": passage.get("reference"),
                "version": passage.get("version"),
                "systeme": passage.get("systeme"),
                "libelle": libelle_source(passage),
            })

        indice = indices_sources[cle]
        etape = passage.get("etape")
        titre_etape = f"Étape {etape}" if etape is not None else "Passage"
        blocs.append(
            f"[S{indice}] {titre_etape}\n{neutraliser(texte).strip()}"
        )

    return {
        "contexte": "\n\n".join(blocs),
        "sources": sources,
    }


def preparer_contexte_recherche(
    question,
    systeme=None,
    k=4,
    rechercher_fn=rechercher,
):
    """Recherche puis prépare le contexte et les sources."""
    passages = rechercher_fn(question, systeme=systeme, k=k)
    return preparer_contexte(passages)
