"""Accès à la base et identité de l'utilisateur."""

import hmac
import sqlite3
from contextlib import contextmanager

from fastmcp.exceptions import ToolError
from fastmcp.server.dependencies import get_http_headers

from mcp_server.config import BASE, CLE


@contextmanager
def ouvrir():
    """Ouvre la base, enregistre si tout va bien, annule en cas d'erreur."""
    if not BASE.exists():
        raise ToolError("Base introuvable. Lancez : python data/init_db.py")
    cx = sqlite3.connect(BASE)
    cx.row_factory = sqlite3.Row
    cx.execute("PRAGMA foreign_keys = ON")
    try:
        with cx:
            yield cx
    except sqlite3.IntegrityError as erreur:
        raise ToolError(f"Refusé par la base : {erreur}.") from erreur
    finally:
        cx.close()


def utilisateur_connecte(cx):
    """Lit l'utilisateur envoyé par le backend, après avoir vérifié la clé secrète."""
    entetes = get_http_headers()
    cle_recue = entetes.get("x-mcp-cle", "")
    if not CLE or not hmac.compare_digest(cle_recue.encode(), CLE.encode()):
        raise ToolError("Accès refusé au serveur MCP.")
    utilisateur = cx.execute(
        "SELECT id, role, site_id FROM utilisateurs WHERE id = ? AND actif = 1",
        (entetes.get("x-utilisateur-id"),),
    ).fetchone()
    if utilisateur is None:
        raise ToolError("Utilisateur inconnu ou désactivé.")
    return utilisateur


def trouver_id(cx, table, nom):
    """Retrouve l'identifiant d'un site, d'un service ou d'une catégorie par son nom."""
    lignes = cx.execute(f"SELECT id, nom FROM {table} ORDER BY nom").fetchall()
    for ligne in lignes:
        if ligne["nom"].lower() == nom.strip().lower():
            return ligne["id"]
    possibles = ", ".join(ligne["nom"] for ligne in lignes)
    raise ToolError(f"« {nom} » n'existe pas dans {table}. Valeurs possibles : {possibles}.")