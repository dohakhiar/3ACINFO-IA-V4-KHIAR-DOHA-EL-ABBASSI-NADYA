"""Client MCP, utilisé par l'agent pour parler au serveur."""

from fastmcp import Client
from fastmcp.client.transports import StreamableHttpTransport

from mcp_server.config import CLE, URL


def client_mcp(utilisateur_id):
    """Prépare une connexion au nom d'un utilisateur."""
    entetes = {"X-MCP-Cle": CLE, "X-Utilisateur-Id": str(utilisateur_id)}
    return Client(StreamableHttpTransport(URL, headers=entetes))