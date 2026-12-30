"""Essai du serveur, sans IA. Le serveur doit tourner dans un autre terminal.

    python -m mcp_server.essai
"""

import asyncio
import json

from fastmcp.exceptions import ToolError

from mcp_server.client import client_mcp

IMANE, REDA, HAJAR = 1, 2, 7


async def appeler(client, outil, **parametres):
    print(f"\n{outil} {parametres}")
    try:
        resultat = await client.call_tool(outil, parametres)
        print(json.dumps(resultat.structured_content, ensure_ascii=False, indent=2))
    except ToolError as erreur:
        print("  Refusé :", erreur)


async def main():
    async with client_mcp(IMANE) as client:
        outils = await client.list_tools()
        print("Outils découverts :", [outil.name for outil in outils])
        print("\n===== IMANE =====")
        await appeler(client, "rechercher_actifs_incidents", objet="equipement", mots="PC")
        await appeler(client, "consulter_tickets")
        await appeler(client, "consulter_tickets", numero="INC-1042")

    async with client_mcp(REDA) as client:
        print("\n===== REDA =====")
        await appeler(client, "consulter_tickets", numero="INC-1042")

    async with client_mcp(HAJAR) as client:
        print("\n===== HAJAR =====")
        await appeler(client, "rechercher_actifs_incidents", objet="incident")
        await appeler(client, "rechercher_actifs_incidents", objet="equipement", mots="imprimante 2e étage")
        await appeler(client, "rechercher_actifs_incidents", objet="service", etat="cassé")


asyncio.run(main())