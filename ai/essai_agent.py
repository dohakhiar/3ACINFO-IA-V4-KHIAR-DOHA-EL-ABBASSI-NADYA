"""Discussion avec l'agent dans le terminal. Le serveur MCP doit tourner.

    python -m ai.essai_agent        parle en tant qu'Imane (1)
    python -m ai.essai_agent 7      parle en tant que Hajar (7)
"""

import asyncio
import sys

from langgraph.checkpoint.memory import InMemorySaver

from ai.agent import creer_agent
from ai.profil import lire_profil


async def main():
    profil = lire_profil(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    try:
        agent = await creer_agent(profil, InMemorySaver())
    except RuntimeError as erreur:
        raise SystemExit(f"Impossible de démarrer l'agent : {erreur}")
    conversation = {"configurable": {"thread_id": "essai"}}
    print(f"Vous êtes {profil.prenom} ({profil.equipement}, {profil.systeme}). Tapez « fin » pour quitter.")

    deja_vus = 0
    while (question := input("\nVous : ").strip()) != "fin":
        if not question:
            continue
        etat = await agent.ainvoke({"messages": [("human", question)]}, conversation, context=profil)
        for message in etat["messages"][deja_vus:]:
            for appel in getattr(message, "tool_calls", []):
                print(f"  [outil] {appel['name']} {appel['args']}")
        deja_vus = len(etat["messages"])
        print("\nResolvIT :", etat["messages"][-1].text)


if __name__ == "__main__":
    asyncio.run(main())