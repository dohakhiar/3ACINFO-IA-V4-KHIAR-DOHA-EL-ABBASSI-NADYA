"""Format structuré d'un brouillon de ticket, rempli par le modèle."""

from typing import Literal

from pydantic import BaseModel, Field


class BrouillonTicket(BaseModel):
    """Brouillon de ticket d'assistance."""

    titre: str = Field(description="Résumé court du problème")
    symptomes: str = Field(description="Ce que l'utilisateur observe, avec le message d'erreur")
    essais_realises: str = Field(description="Étapes déjà essayées et leur résultat, ou « Aucun »")
    categorie: Literal["Réseau", "VPN", "Messagerie", "Impression", "Compte", "Logiciel", "Matériel", "Sécurité"]
    service: Literal["Wi-Fi", "VPN", "Messagerie", "Impression", "Comptes et accès",
                     "Partage de fichiers", "Téléphonie", "Postes de travail"]
    equipement: str | None = Field(description="Code de l'équipement, par exemple PC-001, ou null")
    impact: Literal[1, 2, 3] = Field(description="1 = une personne, 2 = une équipe, 3 = tout un site")
    urgence: Literal[1, 2, 3] = Field(description="1 = peut attendre, 2 = travail gêné, 3 = travail bloqué")