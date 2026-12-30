"""Outil consulter_tickets."""

from typing import Annotated, Literal

from fastmcp.exceptions import ToolError
from pydantic import Field

from mcp_server.base import ouvrir, trouver_id, utilisateur_connecte

TICKETS = """
SELECT t.id, t.numero, t.titre, t.statut, t.priorite, c.nom AS categorie, s.nom AS service,
       e.code AS equipement, i.numero AS incident,
       d.prenom || ' ' || d.nom AS demandeur, k.prenom || ' ' || k.nom AS technicien,
       t.date_creation, t.date_echeance, t.date_cloture, t.description, t.essais_realises
FROM tickets t
JOIN categories c ON c.id = t.categorie_id
JOIN services s ON s.id = t.service_id
JOIN utilisateurs d ON d.id = t.demandeur_id
LEFT JOIN utilisateurs k ON k.id = t.technicien_id
LEFT JOIN equipements e ON e.id = t.equipement_id
LEFT JOIN incidents i ON i.id = t.incident_id
WHERE (:role <> 'utilisateur' OR t.demandeur_id = :moi)
  AND (:numero IS NULL OR t.numero = :numero)
  AND (:statut IS NULL OR t.statut = :statut)
  AND (:categorie IS NULL OR t.categorie_id = :categorie)
  AND (:depuis IS NULL OR date(t.date_creation) >= :depuis)
ORDER BY t.date_creation DESC"""

HISTORIQUE = """
SELECT i.date, i.type, u.prenom || ' ' || u.nom AS auteur, i.contenu
FROM interventions i
JOIN utilisateurs u ON u.id = i.auteur_id
WHERE i.ticket_id = ?
ORDER BY i.date, i.id"""


def consulter_tickets(
    numero: Annotated[str | None, Field(description="Numéro du ticket, par exemple INC-1042")] = None,
    statut: Annotated[Literal["ouvert", "en_cours", "resolu", "cloture", "rouvert"] | None, Field(description="Statut recherché")] = None,
    categorie: Annotated[str | None, Field(description="Réseau, VPN, Messagerie, Impression, Compte, Logiciel, Matériel ou Sécurité")] = None,
    depuis: Annotated[str | None, Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Tickets créés depuis cette date, AAAA-MM-JJ")] = None,
) -> list[dict]:
    """Lit les tickets de l'utilisateur connecté, du plus récent au plus ancien.
    Avec un numéro, donne aussi la description, les essais réalisés et l'historique."""
    if numero:
        numero = numero.strip().upper()

    with ouvrir() as cx:
        utilisateur = utilisateur_connecte(cx)
        lignes = cx.execute(TICKETS, {
            "role": utilisateur["role"], "moi": utilisateur["id"],
            "numero": numero, "statut": statut, "depuis": depuis,
            "categorie": trouver_id(cx, "categories", categorie) if categorie else None,
        }).fetchall()
        if numero and not lignes:
            raise ToolError(f"Ticket {numero} introuvable parmi vos tickets.")

        tickets = [dict(ligne) for ligne in lignes]
        for ticket in tickets:
            ticket_id = ticket.pop("id")
            if numero:
                ticket["historique"] = [dict(h) for h in cx.execute(HISTORIQUE, (ticket_id,))]
            else:
                del ticket["description"], ticket["essais_realises"]
    return tickets