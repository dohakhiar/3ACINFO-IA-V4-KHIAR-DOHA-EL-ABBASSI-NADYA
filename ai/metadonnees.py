"""Ajout de métadonnées descriptives aux fragments documentaires."""

import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SYSTEMES = ("Windows 11", "macOS", "Ubuntu 24.04", "Android")
CHAMPS = {
    "référence": "reference",
    "version": "version",
    "statut": "statut",
    "type": "type",
    "catégorie": "categorie",
    "système": "systeme",
}
LIGNE_CHAMP = re.compile(r"^(" + "|".join(CHAMPS) + r")\s*:\s*(.+)$", re.IGNORECASE)
DEBUT_ETAPE = re.compile(r"^(?:étape|etape)\s+(\d+)\b", re.IGNORECASE)


def lire_entete(texte):
    """Lit le titre et les champs placés en tête d'un document.

    L'en-tête s'arrête à la première ligne qui n'est pas un champ : une ligne
    « Version : ... » écrite plus loin dans le document n'est pas prise en compte.
    """
    lignes = [ligne.strip() for ligne in texte.splitlines() if ligne.strip()]
    if not lignes:
        return {}
    entete = {}
    if not LIGNE_CHAMP.match(lignes[0]):
        entete["titre"] = lignes.pop(0)
    for ligne in lignes:
        champ = LIGNE_CHAMP.match(ligne)
        if not champ:
            break
        entete[CHAMPS[champ.group(1).lower()]] = champ.group(2).strip()
    # Sans aucun champ, la première ligne n'est pas forcément un titre.
    return entete if set(entete) - {"titre"} else {}


def normaliser_systeme(valeur):
    """Ramène le système de l'en-tête à une valeur de docs/contrats.md.

    None signifie que le document est valable pour tous les systèmes.
    """
    valeur = (valeur or "").casefold()
    if "windows" in valeur and re.search(r"\b11\b", valeur):
        return "Windows 11"
    return next((s for s in SYSTEMES if s.casefold() in valeur), None)


def enrichir_fragment(source, fragment, entete=None):
    """Ajoute au fragment les métadonnées de son document et son étape.

    Le nom du fichier ne sert que si l'en-tête ne donne pas l'information.
    """
    entete = entete or {}
    nom = Path(source).stem
    etape = DEBUT_ETAPE.match(fragment["texte"].strip())
    statut = entete.get("statut", "").casefold()
    return {
        **fragment,
        "source": source,
        "titre": entete.get("titre") or nom.replace("_", " "),
        "reference": entete.get("reference") or nom.upper(),
        "format": Path(source).suffix.lower().lstrip("."),
        "type": entete.get("type"),
        "categorie": entete.get("categorie"),
        "version": entete.get("version"),
        "systeme": normaliser_systeme(entete.get("systeme") or nom.replace("_", " ")),
        "etape": int(etape.group(1)) if etape else None,
        "obsolete": statut in ("obsolète", "obsolete") or "obsolete" in nom.casefold(),
    }


def enrichir_document(source, fragments):
    """Applique l'en-tête du document, lu dans son premier fragment, à tous."""
    entete = lire_entete(fragments[0]["texte"]) if fragments else {}
    return [enrichir_fragment(source, fragment, entete) for fragment in fragments]


def sauvegarder_metadonnees():
    entree = RACINE / "data" / "chunks"
    sortie = RACINE / "data" / "metadata"
    if not entree.is_dir():
        raise FileNotFoundError("Lancer d'abord python -m ai.chunking")

    fichiers = sorted(entree.rglob("*.json"))
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        fragments = enrichir_document(contenu["source"], contenu["fragments"])
        resultat = {"source": contenu["source"], "fragments": fragments}
        destination = sortie / fichier.relative_to(entree)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return len(fichiers)


if __name__ == "__main__":
    print(f"{sauvegarder_metadonnees()} documents enrichis dans data/metadata/")
