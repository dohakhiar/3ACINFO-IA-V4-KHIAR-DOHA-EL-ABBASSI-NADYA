"""Brouillon de ticket : son format, et l'outil qui le prépare à partir de la conversation."""

import json
import logging
from typing import Literal

from langchain.tools import ToolRuntime
from langchain_core.tools import StructuredTool, ToolException
from pydantic import BaseModel, Field

from ai.profil import Profil
from ai.prompts import SYNTHESE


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


def outil_brouillon(profil, modele):
    """Prépare l'outil qui résume la conversation en brouillon de ticket."""
    chaine = SYNTHESE | modele.with_structured_output(BrouillonTicket)

    async def preparer_ticket(runtime: ToolRuntime[Profil]):
        """Prépare le brouillon d'un nouveau ticket à partir de la conversation.
        À utiliser toujours avant enregistrer_ticket avec l'opération creer. N'enregistre rien."""
        try:
            brouillon = await chaine.ainvoke({
                "prenom": profil.prenom, "role": profil.role, "equipement": profil.equipement,
                "systeme": profil.systeme, "messages": echanges(runtime.state["messages"]),
            })
        except Exception as erreur:
            logging.exception("Brouillon impossible")
            raise ToolException("Le brouillon n'a pas pu être préparé. Dis-le à l'utilisateur.") from erreur
        champs = brouillon.model_dump()
        champs["description"] = champs.pop("symptomes")
        return json.dumps({"operation": "creer", **champs}, ensure_ascii=False)

    return StructuredTool.from_function(coroutine=preparer_ticket, handle_tool_error=True)


def echanges(messages):
    """Garde seulement ce que l'utilisateur et l'assistant se sont dit, sans les appels d'outils."""
    return [(message.type, message.text) for message in messages
            if message.type in ("human", "ai") and message.text]