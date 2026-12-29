"""Ajout de métadonnées descriptives aux fragments documentaires."""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SYSTEMES = ("Windows 11", "macOS", "Ubuntu 24.04", "Android")


def enrichir_fragment(source, fragment):
    """Déduit les indications explicites du nom et du texte."""
    nom = Path(source).stem
    texte = fragment["texte"]
    version = re.search(r"(?:^|[_ -])v(\d+(?:\.\d+)*)\b", nom, re.IGNORECASE)
    etape = re.search(r"\b(?:étape|etape)\s+(\d+)\b", texte, re.IGNORECASE)
    indications = (nom.replace("_", " ") + " " + texte).casefold()
    systeme = next((s for s in SYSTEMES if s.casefold() in indications), None)
    return {
        **fragment,
        "source": source,
        "titre": nom.replace("_", " "),
        "reference": nom.upper(),
        "format": Path(source).suffix.lower().lstrip("."),
        "version": version.group(1) if version else None,
        "systeme": systeme,
        "etape": int(etape.group(1)) if etape else None,
        "obsolete": "obsolete" in nom.casefold() or "obsolète" in nom.casefold(),
    }


def sauvegarder_metadonnees():
    entree = RACINE / "data" / "chunks"
    sortie = RACINE / "data" / "metadata"
    if not entree.is_dir():
        raise FileNotFoundError("Lancer d'abord python -m ai.chunking")

    fichiers = sorted(entree.rglob("*.json"))
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        fragments = [
            enrichir_fragment(contenu["source"], fragment)
            for fragment in contenu["fragments"]
        ]
        resultat = {"source": contenu["source"], "fragments": fragments}
        destination = sortie / fichier.relative_to(entree)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return len(fichiers)


if __name__ == "__main__":
    print(f"{sauvegarder_metadonnees()} documents enrichis dans data/metadata/")
