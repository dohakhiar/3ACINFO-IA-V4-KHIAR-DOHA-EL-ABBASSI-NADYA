"""Nettoyage des textes extraits, en conservant les lignes et paragraphes."""

import json
import re
import unicodedata
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def nettoyer_texte(texte):
    """Normalise Unicode et les espaces sans supprimer la ponctuation."""
    texte = unicodedata.normalize("NFC", texte)
    texte = texte.replace("\ufeff", "").replace("\u00a0", " ")
    texte = texte.replace("\r\n", "\n").replace("\r", "\n")
    lignes = [re.sub(r"[ \t]+", " ", ligne).strip() for ligne in texte.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lignes)).strip()


def sauvegarder_textes_nettoyes():
    """Écrit un JSON nettoyé pour chaque JSON extrait."""
    entree = RACINE / "data" / "extracted"
    sortie = RACINE / "data" / "cleaned"
    if not entree.is_dir():
        raise FileNotFoundError("Lancer d'abord python -m ai.extraction")

    fichiers = sorted(entree.rglob("*.json"))
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        contenu["texte"] = nettoyer_texte(contenu["texte"])
        destination = sortie / fichier.relative_to(entree)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return len(fichiers)


if __name__ == "__main__":
    print(f"{sauvegarder_textes_nettoyes()} documents nettoyés dans data/cleaned/")
