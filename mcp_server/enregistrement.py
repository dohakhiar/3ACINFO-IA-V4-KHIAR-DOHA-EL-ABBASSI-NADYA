"""Outil enregistrer_ticket : le seul outil MCP qui écrit dans la base."""

from typing import Annotated, Literal

from fastmcp.exceptions import ToolError
from pydantic import Field

from mcp_server.base import ouvrir, trouver_id, utilisateur_connecte
from mcp_server.priorite import calculer_priorite, date_dans


def enregistrer_ticket(
    operation: Annotated[Literal["creer", "completer", "cloturer", "rouvrir"], Field(description="Action à faire")],
    numero: Annotated[str | None, Field(description="Ticket à modifier, par exemple INC-1042. Inutile pour creer")] = None,
    commentaire: Annotated[str | None, Field(description="Texte ajouté au suivi. Obligatoire pour completer et rouvrir")] = None,
    titre: Annotated[str | None, Field(description="creer : résumé court du problème")] = None,
    description: Annotated[str | None, Field(description="creer : symptômes et message d'erreur")] = None,
    essais_realises: Annotated[str | None, Field(description="creer : étapes déjà essayées sans succès")] = None,
    categorie: Annotated[str | None, Field(description="creer : Réseau, VPN, Messagerie, Impression, Compte, Logiciel, Matériel ou Sécurité")] = None,
    service: Annotated[str | None, Field(description="creer : service touché, par exemple VPN")] = None,
    impact: Annotated[int | None, Field(ge=1, le=3, description="creer : 1 = une personne, 2 = une équipe, 3 = tout un site")] = None,
    urgence: Annotated[int | None, Field(ge=1, le=3, description="creer : 1 = peut attendre, 2 = travail gêné, 3 = travail bloqué")] = None,
    equipement: Annotated[str | None, Field(description="creer : code de l'équipement, par exemple PC-001")] = None,
    incident: Annotated[str | None, Field(description="creer : panne déjà déclarée à rattacher, par exemple PAN-204")] = None,
) -> dict:
    """Crée, complète, clôture ou rouvre un ticket de l'utilisateur connecté.
    L'utilisateur doit avoir confirmé avant l'appel. La priorité est calculée par le serveur."""
    with ouvrir() as cx:
        moi = utilisateur_connecte(cx)
        if operation == "creer":
            exiger(titre=titre, description=description, categorie=categorie,
                   service=service, impact=impact, urgence=urgence)
            service_id = trouver_id(cx, "services", service)
            niveau = calculer_priorite(cx, service_id, impact, urgence)
            ticket_id = cx.execute(
                """INSERT INTO tickets (titre, description, essais_realises, categorie_id, service_id,
                                        equipement_id, incident_id, demandeur_id, impact, urgence, priorite, date_echeance)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (titre, description, essais_realises, trouver_id(cx, "categories", categorie), service_id,
                 trouver_equipement(cx, moi, equipement), trouver_incident(cx, moi, service_id, incident),
                 moi["id"], impact, urgence, niveau["code"], date_dans(niveau["delai_heures"])),
            ).lastrowid
            ajouter_suivi(cx, moi, {"id": ticket_id}, "commentaire", "Ticket créé avec l'assistant.")
        else:
            exiger(numero=numero)
            ticket = trouver_ticket(cx, moi, numero)
            ticket_id = ticket["id"]
            if operation == "completer":
                completer(cx, moi, ticket, commentaire)
            elif operation == "cloturer":
                cloturer(cx, moi, ticket, commentaire)
            else:
                rouvrir(cx, moi, ticket, commentaire)

        resultat = cx.execute(
            "SELECT numero, titre, statut, priorite, date_echeance FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(resultat)


# ---------- Vérifications ----------

def exiger(**champs):
    """Refuse si un champ obligatoire est vide, et dit lequel."""
    manquants = [nom for nom, valeur in champs.items() if valeur is None or not str(valeur).strip()]
    if manquants:
        raise ToolError(f"Informations manquantes : {', '.join(manquants)}.")


def trouver_equipement(cx, moi, code):
    """L'équipement doit être attribué à l'utilisateur, ou partagé sur son site."""
    if not code:
        return None
    ligne = cx.execute(
        """SELECT id FROM equipements
           WHERE code = ? AND (utilisateur_id = ? OR (utilisateur_id IS NULL AND site_id = ?))""",
        (code.strip().upper(), moi["id"], moi["site_id"])).fetchone()
    if ligne is None:
        raise ToolError(f"Équipement {code} inconnu ou non attribué à l'utilisateur.")
    return ligne["id"]


def trouver_incident(cx, moi, service_id, numero):
    """Évite les doublons : signale la panne déjà déclarée, ou rattache le ticket à cette panne."""
    pannes = cx.execute(
        """SELECT id, numero, titre FROM incidents
           WHERE service_id = ? AND statut = 'en_cours' AND (site_id IS NULL OR site_id = ?)""",
        (service_id, moi["site_id"])).fetchall()
    if numero:
        for panne in pannes:
            if panne["numero"] == numero.strip().upper():
                return panne["id"]
        raise ToolError(f"{numero} n'est pas une panne en cours pour ce service et ce site.")
    if pannes:
        connues = ", ".join(f"{panne['numero']} ({panne['titre']})" for panne in pannes)
        raise ToolError(f"Panne déjà déclarée : {connues}. Informe l'utilisateur. "
                        "S'il veut quand même un ticket, indique ce numéro dans incident.")
    return None


def trouver_ticket(cx, moi, numero):
    """Seuls le demandeur et le technicien affecté peuvent modifier un ticket."""
    ticket = cx.execute(
        "SELECT * FROM tickets WHERE numero = ? AND (demandeur_id = ? OR technicien_id = ?)",
        (numero.strip().upper(), moi["id"], moi["id"])).fetchone()
    if ticket is None:
        raise ToolError(f"Ticket {numero} introuvable parmi vos tickets.")
    return ticket


# ---------- Modifications ----------

def ajouter_suivi(cx, moi, ticket, type_, contenu):
    cx.execute("INSERT INTO interventions (ticket_id, auteur_id, type, contenu) VALUES (?, ?, ?, ?)",
               (ticket["id"], moi["id"], type_, contenu))


def completer(cx, moi, ticket, commentaire):
    exiger(commentaire=commentaire)
    if ticket["statut"] == "cloture":
        raise ToolError(f"Le ticket {ticket['numero']} est clôturé. Il faut d'abord le rouvrir.")
    ajouter_suivi(cx, moi, ticket, "commentaire", commentaire)


def cloturer(cx, moi, ticket, commentaire):
    if ticket["statut"] == "cloture":
        raise ToolError(f"Le ticket {ticket['numero']} est déjà clôturé.")
    cx.execute("UPDATE tickets SET statut = 'cloture' WHERE id = ?", (ticket["id"],))
    ajouter_suivi(cx, moi, ticket, "cloture", commentaire or "Ticket clôturé à la demande de l'utilisateur.")


def rouvrir(cx, moi, ticket, commentaire):
    exiger(commentaire=commentaire)
    if ticket["statut"] not in ("resolu", "cloture"):
        raise ToolError(f"Le ticket {ticket['numero']} n'est pas terminé, il n'y a rien à rouvrir.")
    niveau = calculer_priorite(cx, ticket["service_id"], ticket["impact"], ticket["urgence"])
    cx.execute("UPDATE tickets SET statut = 'rouvert', date_echeance = ? WHERE id = ?",
               (date_dans(niveau["delai_heures"]), ticket["id"]))
    ajouter_suivi(cx, moi, ticket, "reouverture", commentaire)