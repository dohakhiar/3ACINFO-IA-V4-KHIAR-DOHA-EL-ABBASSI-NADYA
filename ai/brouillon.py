"""Brouillon de ticket : son format, l'outil qui le prépare et l'enchaînement vers l'enregistrement."""

import json
import logging
import uuid
from typing import Literal

from langchain.agents.middleware import wrap_model_call
from langchain.tools import ToolRuntime
from langchain_core.messages import AIMessage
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
    equipement: str | None = Field(description="Code de l'appareil en panne. PC-001 seulement si le problème vient de "
                                                          "l'ordinateur. Pour une imprimante ou une souris sans code connu : null")
    impact: Literal[1, 2, 3] = Field(description="1 = une personne, 2 = une équipe, 3 = tout un site. "
                                                       "Toujours 1 si l'utilisateur n'a pas parlé d'autres personnes")
    urgence: Literal[1, 2, 3] = Field(description="1 = peut attendre, 2 = travail gêné, 3 = travail bloqué")
    incident: str | None = Field(default=None, description="Numéro PAN de la panne, seulement si l'utilisateur veut "
                                                           "y rattacher son ticket, sinon null")


def outil_brouillon(profil, modele):
    """Prépare l'outil qui résume la conversation en brouillon de ticket."""
    chaine = SYNTHESE | modele.with_structured_output(BrouillonTicket)

    async def preparer_ticket(runtime: ToolRuntime[Profil]):
        """Prépare le brouillon d'un nouveau ticket à partir de la conversation.
        À utiliser pour tout nouveau ticket. L'application demande ensuite la confirmation."""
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


@wrap_model_call
async def enregistrer_apres_brouillon(requete, executer):
    """Après un brouillon, demande l'enregistrement sans repasser par l'IA, qui pourrait l'oublier."""
    dernier = requete.messages[-1]
    if dernier.type == "tool" and dernier.name == "preparer_ticket" and dernier.status != "error":
        appel = {"name": "enregistrer_ticket", "args": json.loads(dernier.text), "id": f"ticket_{uuid.uuid4().hex}"}
        return AIMessage("", tool_calls=[appel])
    return await executer(requete)


def echanges(messages):
    """Garde seulement ce que l'utilisateur et l'assistant se sont dit, sans les appels d'outils."""
    return [(message.type, message.text) for message in messages
            if message.type in ("human", "ai") and message.text]
