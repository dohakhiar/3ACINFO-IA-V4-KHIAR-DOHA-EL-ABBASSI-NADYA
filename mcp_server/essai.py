"""Essai du serveur, sans IA. Le serveur doit tourner dans un autre terminal.

    python -m mcp_server.essai
"""

import asyncio

from fastmcp.exceptions import ToolError

from mcp_server.client import client_mcp

IMANE = 1


async def appeler(client, outil, **parametres):
    print(f"\n{outil} {parametres}")
    try:
        resultat = await client.call_tool(outil, parametres)
        print("  Résultat :", resultat.structured_content)
    except ToolError as erreur:
        print("  Refusé :", erreur)


async def main():
    async with client_mcp(IMANE) as client:
        outils = await client.list_tools()
        print("Outils découverts :", [outil.name for outil in outils])
        await appeler(client, "evaluer_priorite", service="VPN", impact=1, urgence=3)
        await appeler(client, "evaluer_priorite", service="Impression", impact=2, urgence=2)
        await appeler(client, "evaluer_priorite", service="Cafetière", impact=1, urgence=1)

    async with client_mcp(999) as client:
        await appeler(client, "evaluer_priorite", service="VPN", impact=1, urgence=3)


asyncio.run(main())