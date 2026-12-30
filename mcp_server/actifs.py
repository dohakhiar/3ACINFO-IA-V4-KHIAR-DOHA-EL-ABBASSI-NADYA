"""Outil rechercher_actifs_incidents."""

from typing import Annotated, Literal

from fastmcp.exceptions import ToolError
from pydantic import Field

from mcp_server.base import ouvrir, trouver_id, utilisateur_connecte

EQUIPEMENTS = """
SELECT e.code AS identifiant, e.type, e.modele, e.systeme, e.emplacement, e.etat, s.nom AS site
FROM equipements e
JOIN sites s ON s.id = e.site_id
WHERE (:site IS NULL OR e.site_id = :site)
  AND (:etat IS NULL OR e.etat = :etat)
  AND (:role <> 'utilisateur' OR e.utilisateur_id IS NULL OR e.utilisateur_id = :moi)
ORDER BY e.code"""

SERVICES = """
SELECT v.service AS identifiant, v.etat, v.site,
       (SELECT group_concat(i.numero, ', ') FROM incidents i
        WHERE i.service_id = v.service_id AND i.statut = 'en_cours'
          AND (i.site_id IS NULL OR i.site_id = v.site_id)) AS incident_associe
FROM etat_services v
WHERE (:site IS NULL OR v.site_id = :site)
  AND (:etat IS NULL OR v.etat = :etat)
ORDER BY v.service, v.site"""

INCIDENTS = """
SELECT i.numero AS identifiant, i.titre, i.description, s.nom AS service,
       COALESCE(si.nom, 'tous les sites') AS site, i.gravite, i.statut AS etat, i.date_debut, i.date_fin
FROM incidents i
JOIN services s ON s.id = i.service_id
LEFT JOIN sites si ON si.id = i.site_id
WHERE (:site IS NULL OR i.site_id IS NULL OR i.site_id = :site)
  AND i.statut = COALESCE(:etat, 'en_cours')
  AND (:depuis IS NULL OR date(i.date_debut) >= :depuis)
ORDER BY i.date_debut DESC"""

# Pour chaque objet : la requête et les états possibles
RECHERCHES = {
    "equipement": (EQUIPEMENTS, ["en_service", "en_panne", "en_maintenance"]),
    "service": (SERVICES, ["operationnel", "degrade", "panne"]),
    "incident": (INCIDENTS, ["en_cours", "resolu"]),
}


def rechercher_actifs_incidents(
    objet: Annotated[Literal["equipement", "service", "incident"], Field(description="Ce qu'il faut chercher")],
    mots: Annotated[str | None, Field(description="Mots à trouver, par exemple : imprimante 2e étage, VPN, PC-001")] = None,
    site: Annotated[str | None, Field(description="Casablanca, Rabat, Tanger ou tous. Par défaut : le site de l'utilisateur")] = None,
    etat: Annotated[str | None, Field(description="equipement : en_service, en_panne, en_maintenance. service : operationnel, degrade, panne. incident : en_cours (par défaut) ou resolu")] = None,
    depuis: Annotated[str | None, Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Incidents déclarés depuis cette date, AAAA-MM-JJ")] = None,
) -> list[dict]:
    """Cherche des équipements, l'état des services ou les pannes déjà déclarées (incidents).
    À utiliser avant de créer un ticket, pour savoir si la panne est déjà connue."""
    requete, etats = RECHERCHES[objet]
    if etat and etat not in etats:
        raise ToolError(f"État « {etat} » impossible pour {objet}. Valeurs possibles : {', '.join(etats)}.")

    with ouvrir() as cx:
        utilisateur = utilisateur_connecte(cx)
        if site is None:
            site_id = utilisateur["site_id"]
        elif site.strip().lower() == "tous":
            site_id = None
        else:
            site_id = trouver_id(cx, "sites", site)
        lignes = cx.execute(requete, {
            "site": site_id, "etat": etat, "depuis": depuis,
            "role": utilisateur["role"], "moi": utilisateur["id"],
        }).fetchall()

    resultats = [dict(ligne) for ligne in lignes]
    if mots:
        resultats = [r for r in resultats if contient(r, mots)]
    return resultats


def contient(resultat, mots):
    """Vrai si tous les mots se trouvent dans le résultat."""
    texte = " ".join(str(valeur) for valeur in resultat.values()).lower()
    return all(mot in texte for mot in mots.lower().split())