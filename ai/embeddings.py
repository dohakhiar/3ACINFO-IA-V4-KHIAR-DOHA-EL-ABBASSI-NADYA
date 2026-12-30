"""Génération des embeddings des fragments documentaires."""

import json
from pathlib import Path

from ai.metadonnees import LIGNE_CHAMP

RACINE = Path(__file__).resolve().parent.parent
MODELE_PAR_DEFAUT = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def charger_modele(nom_modele=MODELE_PAR_DEFAUT):
    """Charge le modèle SentenceTransformer demandé."""
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as erreur:
        raise RuntimeError(
            "Installez les dépendances avec "
            "python -m pip install -r ai/requirements-rag.txt"
        ) from erreur
    return SentenceTransformer(nom_modele)


def texte_a_encoder(fragment):
    """Prépare le texte vectorisé : titre et catégorie du document, puis contenu.

    Chaque étape garde ainsi le sujet de sa procédure, et les lignes de l'en-tête
    (Référence, Version, Statut...) ne brouillent pas la recherche. Le texte
    affiché à l'utilisateur, lui, n'est pas modifié.
    """
    titre = fragment.get("titre")
    lignes = [ligne.strip() for ligne in fragment["texte"].splitlines() if ligne.strip()]
    if lignes and lignes[0] == titre:
        lignes.pop(0)
        while lignes and LIGNE_CHAMP.match(lignes[0]):
            lignes.pop(0)
    sujet = " - ".join(v for v in (titre, fragment.get("categorie")) if v)
    return "\n".join(([sujet] if sujet else []) + lignes)


def generer_embeddings(
    dossier_entree,
    dossier_sortie,
    encodeur=None,
    nom_modele=MODELE_PAR_DEFAUT,
):
    """Encode les fragments JSON de metadata et écrit un JSON par document."""
    dossier_entree = Path(dossier_entree)
    dossier_sortie = Path(dossier_sortie)
    if not dossier_entree.is_dir():
        raise FileNotFoundError(
            "Lancer d'abord python -m ai.metadonnees"
        )

    encodeur = encodeur or charger_modele(nom_modele)
    fichiers = sorted(dossier_entree.rglob("*.json"))
    for fichier in fichiers:
        contenu = json.loads(fichier.read_text(encoding="utf-8"))
        fragments = contenu["fragments"]
        textes = [texte_a_encoder(fragment) for fragment in fragments]
        vecteurs = encodeur.encode(textes, convert_to_numpy=True)
        if len(vecteurs) != len(fragments):
            raise RuntimeError(
                f"Nombre de vecteurs inattendu pour {fichier.name}"
            )

        resultat = {
            "source": contenu["source"],
            "modele": nom_modele,
            "dimension": int(vecteurs.shape[1]),
            "fragments": [
                {**fragment, "embedding": vecteur.tolist()}
                for fragment, vecteur in zip(fragments, vecteurs)
            ],
        }
        destination = dossier_sortie / fichier.relative_to(dossier_entree)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(resultat, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return len(fichiers)


def sauvegarder_embeddings(
    encodeur=None,
    nom_modele=MODELE_PAR_DEFAUT,
):
    """Génère les embeddings du corpus depuis data/metadata."""
    return generer_embeddings(
        RACINE / "data" / "metadata",
        RACINE / "data" / "embeddings",
        encodeur=encodeur,
        nom_modele=nom_modele,
    )


if __name__ == "__main__":
    print(
        f"{sauvegarder_embeddings()} documents vectorisés "
        "dans data/embeddings/"
    )
