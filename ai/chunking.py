"""Découpage des textes nettoyés en fragments ordonnés."""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
DEBUT_ETAPE = re.compile(r"^(?:étape|etape)\s+\d+\b", re.IGNORECASE)


def decouper_texte(texte, taille_cible=1000):
    """Regroupe les paragraphes sans couper une ligne ou une étape."""
    if taille_cible < 1:
        raise ValueError("La taille cible doit être positive.")
    if not texte.strip():
        return []

    blocs = []
    courant = ""
    for ligne in texte.splitlines():
        if DEBUT_ETAPE.match(ligne.strip()) and courant:
            blocs.append(courant.strip())
            courant = ""
        courant += ligne + "\n"
        if not ligne.strip() and len(courant) >= taille_cible:
            blocs.append(courant.strip())
            courant = ""
    if courant.strip():
        blocs.append(courant.strip())
    return [{"numero": i, "texte": bloc} for i, bloc in enumerate(blocs, 1) if bloc]


def sauvegarder_fragments():
    entree = RACINE / "data" / "cleaned"
    sortie = RACINE / "data" / "chunks"
    if not entree.is_dir():
        raise FileNotFoundError("Lancer d'abord python -m ai.nettoyage")

    fichiers = sorted(entree.rglob("*.json"))
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        resultat = {
            "source": contenu["source"],
            "fragments": decouper_texte(contenu["texte"]),
        }
        destination = sortie / fichier.relative_to(entree)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return len(fichiers)


if __name__ == "__main__":
    print(f"{sauvegarder_fragments()} documents découpés dans data/chunks/")
