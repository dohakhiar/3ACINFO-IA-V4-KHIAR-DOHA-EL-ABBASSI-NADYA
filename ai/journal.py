"""Journal des opérations de l'agent, lu par l'administrateur."""

import json
import logging
import sqlite3

from backend.base import chemin_base, ouvrir


def noter(utilisateur_id, conversation, outil, parametres, resultat, statut, confirme):
    """Ajoute une ligne dans journal_agent. Une panne du journal ne bloque pas l'utilisateur."""
    conversation_id = int(conversation) if conversation.isdigit() else None
    try:
        cx = ouvrir(chemin_base())
        try:
            with cx:
                cx.execute(
                    """INSERT INTO journal_agent
                           (utilisateur_id, conversation_id, outil, parametres, resultat, statut, confirme)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (utilisateur_id, conversation_id, outil,
                     json.dumps(parametres, ensure_ascii=False), resultat, statut, int(confirme)))
        finally:
            cx.close()
    except (sqlite3.Error, OSError):
        logging.exception("Journal de l'agent indisponible")