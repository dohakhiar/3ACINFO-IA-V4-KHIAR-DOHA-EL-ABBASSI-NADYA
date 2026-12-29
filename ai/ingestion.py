"""Repérage des documents du corpus, avant extraction du texte."""

from pathlib import Path

CORPUS_PAR_DEFAUT = Path(__file__).resolve().parent / "corpus"
FORMATS_ACCEPTES = {".pdf", ".docx", ".txt"}


def lister_documents(dossier=CORPUS_PAR_DEFAUT):
    """Retourne les chemins des documents pris en charge, dans un ordre stable."""
    dossier = Path(dossier)
    if not dossier.is_dir():
        raise FileNotFoundError(f"Dossier de corpus introuvable : {dossier}")
    return sorted(
        chemin for chemin in dossier.rglob("*")
        if chemin.is_file()
        and chemin.suffix.lower() in FORMATS_ACCEPTES
        and not chemin.name.startswith("~$")
    )
