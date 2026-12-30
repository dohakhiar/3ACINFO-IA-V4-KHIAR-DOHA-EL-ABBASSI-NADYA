"""Accès à la base SQLite partagée avec le serveur MCP."""

import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")


def chemin_base():
    """Lit DATABASE_URL. Un chemin relatif part de la racine du projet."""
    url = os.getenv("DATABASE_URL") or "sqlite:///./resolvit.db"
    if not url.startswith("sqlite:///"):
        raise RuntimeError("DATABASE_URL doit commencer par sqlite:///")
    return RACINE / url.removeprefix("sqlite:///")


def ouvrir(chemin):
    """Ouvre la base existante, avec les clés étrangères activées."""
    if not Path(chemin).is_file():
        # sqlite3 créerait sinon un fichier vide, sans aucune table.
        raise FileNotFoundError(chemin)
    # Une requête FastAPI peut passer d'un thread à l'autre, jamais en même temps.
    cx = sqlite3.connect(chemin, check_same_thread=False)
    cx.row_factory = sqlite3.Row
    cx.execute("PRAGMA foreign_keys = ON")
    return cx


def lister(cx, sql, valeurs=()):
    return [dict(ligne) for ligne in cx.execute(sql, valeurs)]


def lire(cx, sql, valeurs=()):
    ligne = cx.execute(sql, valeurs).fetchone()
    return dict(ligne) if ligne else None


def modifier(cx, table, identifiant, champs):
    """Met à jour les colonnes données. Les noms viennent des modèles, jamais du client."""
    if champs:
        colonnes = ", ".join(f"{nom} = ?" for nom in champs)
        cx.execute(f"UPDATE {table} SET {colonnes} WHERE id = ?", (*champs.values(), identifiant))
