"""Serveur MCP de ResolvIT.

    python -m mcp_server.serveur
"""

from urllib.parse import urlparse

from fastmcp import FastMCP

from mcp_server.config import CLE, URL
from mcp_server.priorite import evaluer_priorite

mcp = FastMCP("ResolvIT")
mcp.tool(evaluer_priorite)


if __name__ == "__main__":
    if not CLE:
        raise SystemExit("MCP_CLE est vide dans le fichier .env.")
    adresse = urlparse(URL)
    print(f"Serveur MCP prêt : {URL} (Ctrl+C pour arrêter)")
    mcp.run(transport="http", host=adresse.hostname, port=adresse.port, path=adresse.path,
            show_banner=False, log_level="WARNING")