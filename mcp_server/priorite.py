"""Outil evaluer_priorite."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from pydantic import Field

from mcp_server.base import ouvrir, trouver_id, utilisateur_connecte


def date_dans(heures):
    """Date et heure UTC, dans un certain nombre d'heures."""
    return (datetime.now(timezone.utc) + timedelta(hours=heures)).strftime("%Y-%m-%d %H:%M:%S")


def calculer_priorite(cx, service_id, impact, urgence):
    """Lit la priorité dans la matrice de la base."""
    return cx.execute(
        """SELECT p.code, p.libelle, p.delai_heures
           FROM services s
           JOIN matrice_priorite m ON m.criticite = s.criticite
           JOIN priorites p ON p.code = m.priorite
           WHERE s.id = ? AND m.impact = ? AND m.urgence = ?""",
        (service_id, impact, urgence),
    ).fetchone()


def evaluer_priorite(
    service: Annotated[str, Field(description="Service touché, par exemple VPN ou Impression")],
    impact: Annotated[int, Field(ge=1, le=3, description="1 = une personne, 2 = une équipe, 3 = tout un site")],
    urgence: Annotated[int, Field(ge=1, le=3, description="1 = peut attendre, 2 = travail gêné, 3 = travail bloqué")],
) -> dict:
    """Calcule la priorité d'un problème et la date limite pour le résoudre. Ne crée aucun ticket."""
    with ouvrir() as cx:
        utilisateur_connecte(cx)
        service_id = trouver_id(cx, "services", service)
        niveau = calculer_priorite(cx, service_id, impact, urgence)
    return {
        "priorite": niveau["code"],
        "libelle": niveau["libelle"],
        "delai_heures": niveau["delai_heures"],
        "date_echeance": date_dans(niveau["delai_heures"]),
    }