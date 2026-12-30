"""Les outils de l'agent : ceux du serveur MCP et la recherche documentaire."""

import json
import logging

from fastmcp.exceptions import ToolError
from langchain_core.tools import StructuredTool, ToolException

from ai.documentation import lire_documentation
from mcp_server.client import client_mcp


async def outils_mcp(utilisateur_id):
    """Découvre les outils du serveur MCP et les convertit pour LangChain."""
    async with client_mcp(utilisateur_id) as client:
        definitions = await client.list_tools()
    return [convertir(definition, utilisateur_id) for definition in definitions]


def convertir(definition, utilisateur_id):
    """Transforme un outil MCP en outil LangChain."""

    async def appeler(**parametres):
        try:
            async with client_mcp(utilisateur_id) as client:
                resultat = await client.call_tool(definition.name, parametres)
        except ToolError as erreur:
            raise ToolException(f"Refusé : {erreur}") from erreur
        except (RuntimeError, OSError) as erreur:
            raise ToolException("Le serveur MCP est indisponible. Dis-le à l'utilisateur.") from erreur
        return json.dumps(resultat.structured_content, ensure_ascii=False)

    return StructuredTool(
        name=definition.name,
        description=definition.description,
        args_schema=definition.input_schema,
        coroutine=appeler,
        handle_tool_error=True,
    )


def outil_documentation(profil):
    """Prépare la recherche documentaire, adaptée au système de l'utilisateur."""

    def rechercher_documentation(question: str):
        """Cherche une procédure ou une règle dans la documentation du support.
        À utiliser pour résoudre une panne, expliquer une configuration ou une règle."""
        systeme = None if profil.systeme == "inconnu" else profil.systeme
        try:
            resultat = lire_documentation(question, systeme=systeme)
        except Exception as erreur:
            logging.exception("Recherche documentaire impossible")
            raise ToolException("La documentation est indisponible. Dis-le à l'utilisateur.") from erreur
        if not resultat["sources"]:
            return "Aucun document ne répond à cette question.", resultat
        titres = ", ".join(f"[S{s['numero']}] {s['titre']}" for s in resultat["sources"])
        return f"Documents trouvés : {titres}. Leur texte est dans tes consignes.", resultat

    return StructuredTool.from_function(
        rechercher_documentation, response_format="content_and_artifact", handle_tool_error=True)