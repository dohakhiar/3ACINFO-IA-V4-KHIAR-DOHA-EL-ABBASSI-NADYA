"""Tests de l'agent avec un faux modèle et un petit serveur MCP en mémoire."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastmcp import Client, FastMCP  # noqa: E402
from fastmcp.exceptions import ToolError  # noqa: E402
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel  # noqa: E402
from langchain_core.messages import AIMessage, SystemMessage  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402

from ai.agent import creer_agent  # noqa: E402
from ai.outils import outil_documentation, outils_mcp  # noqa: E402
from ai.profil import Profil  # noqa: E402

IMANE = Profil(1, "Imane", "utilisateur", "PC-001", "Windows 11")
CONVERSATION = {"configurable": {"thread_id": "test"}}
DOCUMENT = {"contexte": "[S1] Étape 1\nOuvrir un site web.",
            "sources": [{"numero": 1, "titre": "Dépannage du VPN"}]}

serveur = FastMCP("Essai")


@serveur.tool
def consulter_tickets(numero: str) -> dict:
    """Lit un ticket."""
    if numero != "INC-1":
        raise ToolError("Ticket introuvable")
    return {"numero": numero, "statut": "ouvert"}


@serveur.tool
def enregistrer_ticket(titre: str) -> dict:
    """Crée un ticket."""
    return {"titre": titre}


class FauxModele(FakeMessagesListChatModel):
    """Donne des réponses prévues d'avance et note ce qu'il reçoit."""
    recus: list = []

    def bind_tools(self, tools, **options):
        return self

    def _generate(self, messages, *args, **options):
        self.recus.append(messages)
        return super()._generate(messages, *args, **options)


def appel(outil, **parametres):
    return AIMessage("", tool_calls=[{"name": outil, "args": parametres, "id": outil}])


class TestAgent(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        remplacer = patch("ai.outils.client_mcp", lambda utilisateur_id: Client(serveur))
        remplacer.start()
        self.addCleanup(remplacer.stop)

    async def discuter(self, reponses, questions):
        """Fait répondre l'agent à plusieurs questions dans la même conversation."""
        modele = FauxModele(responses=reponses, recus=[])
        with patch("ai.agent.creer_modele", return_value=modele), \
             patch("ai.outils.lire_documentation", return_value=DOCUMENT):
            agent = await creer_agent(IMANE, InMemorySaver())
            for question in questions:
                etat = await agent.ainvoke({"messages": [("human", question)]}, CONVERSATION, context=IMANE)
        return modele.recus, etat["messages"]

    async def test_outil_mcp_utilise_puis_reponse(self):
        _, messages = await self.discuter(
            [appel("consulter_tickets", numero="INC-1"), AIMessage("Il est ouvert.")], ["Où en est INC-1 ?"])
        self.assertIn('"statut": "ouvert"', messages[2].content)
        self.assertEqual(messages[-1].content, "Il est ouvert.")

    async def test_refus_transmis_a_l_agent(self):
        _, messages = await self.discuter(
            [appel("consulter_tickets", numero="INC-9"), AIMessage("Je ne le trouve pas.")], ["Où en est INC-9 ?"])
        self.assertEqual(messages[2].status, "error")
        self.assertIn("Ticket introuvable", messages[2].content)

    async def test_serveur_mcp_indisponible(self):
        outils = {outil.name: outil for outil in await outils_mcp(1)}
        with patch("ai.outils.client_mcp", side_effect=RuntimeError("connexion impossible")):
            reponse = await outils["consulter_tickets"].ainvoke({"numero": "INC-1"})
        self.assertIn("indisponible", reponse)

    async def test_documentation_indisponible(self):
        outil = outil_documentation(IMANE)
        with patch("ai.outils.lire_documentation", side_effect=RuntimeError("index absent")), self.assertLogs(level="ERROR"):
            reponse = await outil.ainvoke({"question": "VPN"})
        self.assertIn("indisponible", reponse)

    async def test_prompt_change_apres_la_recherche(self):
        recus, _ = await self.discuter(
            [appel("rechercher_documentation", question="VPN"), AIMessage("Étape 1 [S1]")], ["Mon VPN est en panne"])
        avant, apres = (next(m.content for m in r if isinstance(m, SystemMessage)) for r in recus)
        self.assertNotIn("<documentation>", avant)
        self.assertIn("Ouvrir un site web.", apres)

    async def test_memoire_de_la_conversation(self):
        recus, _ = await self.discuter(
            [AIMessage("Quel message ?"), AIMessage("D'accord.")], ["Mon VPN est en panne", "Erreur 403"])
        textes = [m.content for m in recus[1]]
        self.assertIn("Mon VPN est en panne", textes)
        self.assertIn("Quel message ?", textes)

    async def test_ecriture_pas_encore_autorisee(self):
        _, messages = await self.discuter(
            [appel("enregistrer_ticket", titre="VPN"), AIMessage("Impossible.")], ["Crée un ticket"])
        self.assertEqual(messages[2].status, "error")


if __name__ == "__main__":
    unittest.main()