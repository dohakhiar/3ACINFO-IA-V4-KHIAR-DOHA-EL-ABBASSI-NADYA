"""Création du modèle de langage, choisi dans le fichier .env."""

import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

RACINE = Path(__file__).resolve().parent.parent


def creer_modele():
    """Prépare le modèle indiqué par LLM_PROVIDER, LLM_MODEL et LLM_API_KEY."""
    load_dotenv(RACINE / ".env")
    fournisseur = os.getenv("LLM_PROVIDER")
    nom = os.getenv("LLM_MODEL")
    cle = os.getenv("LLM_API_KEY")
    if not fournisseur or not nom:
        raise RuntimeError("LLM_PROVIDER ou LLM_MODEL est vide dans le fichier .env.")

    options = {"temperature": 0}
    if cle:
        options["api_key"] = cle
    return init_chat_model(nom, model_provider=fournisseur, **options)