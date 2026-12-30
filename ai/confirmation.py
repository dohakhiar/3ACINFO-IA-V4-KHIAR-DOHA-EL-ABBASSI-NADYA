"""Contrôle de chaque outil : confirmation avant d'écrire, puis trace dans le journal."""

from langchain.agents.middleware import wrap_tool_call
from langchain_core.messages import ToolMessage
from langgraph.types import interrupt

from ai.journal import noter

A_CONFIRMER = ["enregistrer_ticket"]
REFUS = "L'utilisateur a refusé. Rien n'a été enregistré. Ne recommence que s'il le demande."


@wrap_tool_call
async def controler_outil(requete, executer):
    """Demande l'accord de l'utilisateur si l'outil écrit, l'exécute, puis le note dans le journal."""
    appel = requete.tool_call
    parametres = appel["args"]
    a_confirmer = appel["name"] in A_CONFIRMER

    accepte = True
    if a_confirmer:
        # L'agent s'arrête ici. Il reprend quand l'utilisateur a répondu.
        decision = interrupt({"outil": appel["name"], "parametres": parametres})
        accepte = decision["accepte"] is True
        parametres = decision.get("parametres") or parametres

    if accepte:
        reponse = await executer(requete.override(tool_call={**appel, "args": parametres}))
        statut = "erreur" if reponse.status == "error" else "succes"
    else:
        reponse = ToolMessage(REFUS, name=appel["name"], tool_call_id=appel["id"], status="error")
        statut = "refuse"

    noter(requete.runtime.context.id, requete.runtime.config["configurable"]["thread_id"],
          appel["name"], parametres, reponse.text, statut, a_confirmer and accepte)
    return reponse