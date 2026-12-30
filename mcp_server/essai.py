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
        print("\n===== IMANE : créer un ticket =====")
        await appeler(client, "enregistrer_ticket", operation="creer", titre="VPN en panne")
        await appeler(client, "enregistrer_ticket", operation="creer",
                      titre="VPN en panne", description="Erreur d'authentification avant une réunion.",
                      essais_realises="Connexion Internet vérifiée, client VPN relancé.",
                      categorie="VPN", service="VPN", impact=1, urgence=3, equipement="PC-001")
        await appeler(client, "enregistrer_ticket", operation="cloturer", numero="INC-1038")

    async with client_mcp(REDA) as client:
        print("\n===== REDA : rouvrir et clôturer =====")
        await appeler(client, "enregistrer_ticket", operation="rouvrir", numero="INC-1042",
                      commentaire="Le Wi-Fi recommence à couper.")
        await appeler(client, "enregistrer_ticket", operation="cloturer", numero="INC-1038")
        await appeler(client, "enregistrer_ticket", operation="cloturer", numero="INC-1038")

    async with client_mcp(HAJAR) as client:
        print("\n===== HAJAR : panne déjà connue, puis délai dépassé =====")
        await appeler(client, "enregistrer_ticket", operation="creer",
                      titre="Messagerie bloquée", description="Aucun message reçu.",
                      categorie="Messagerie", service="Messagerie", impact=1, urgence=2)
        await appeler(client, "enregistrer_ticket", operation="rouvrir", numero="INC-1021",
                      commentaire="L'imprimante a encore disparu.")


asyncio.run(main())