"""Tests de la confirmation, du brouillon et du journal, avec un faux modèle."""

import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastmcp import Client, FastMCP  # noqa: E402
from fastmcp.exceptions import ToolError  # noqa: E402
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel  # noqa: E402
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage  # noqa: E402
from langchain_core.runnables import RunnableLambda  # noqa: E402
from langgraph.checkpoint.memory import InMemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402

from ai.agent import creer_agent  # noqa: E402
from ai.brouillon import BrouillonTicket, echanges  # noqa: E402
from ai.journal import noter  # noqa: E402
from ai.profil import Profil  # noqa: E402
from backend.base import lister, ouvrir  # noqa: E402

IMANE = Profil(1, "Imane", "utilisateur", "PC-001", "Windows 11")
CONVERSATION = {"configurable": {"thread_id": "test"}}
BROUILLON = BrouillonTicket(titre="VPN en panne", symptomes="Erreur d'authentification", essais_realises="Aucun",
                            categorie="VPN", service="VPN", equipement="PC-001", impact=1, urgence=3, incident=None)

enregistres = []
serveur = FastMCP("Essai")


@serveur.tool
def enregistrer_ticket(titre: str, operation: str = "", description: str = "", essais_realises: str = "",
                       categorie: str = "", service: str = "", equipement: str | None = None, impact: int = 1,
                       urgence: int = 1, incident: str | None = None) -> dict:
    """Crée un ticket."""
    if titre == "Interdit":
        raise ToolError("Panne déjà déclarée")
    enregistres.append(titre)
    return {"numero": "INC-1", "titre": titre}


class FauxModele(FakeMessagesListChatModel):
    """Donne des réponses prévues d'avance."""

    def bind_tools(self, tools, **options):
        return self

    def with_structured_output(self, schema, **options):
        return RunnableLambda(lambda messages: BROUILLON)


def demander(titre):
    """Réponses du faux modèle : il veut enregistrer un ticket, puis il conclut."""
    appel = {"name": "enregistrer_ticket", "args": {"titre": titre}, "id": "1"}
    return [AIMessage("", tool_calls=[appel]), AIMessage("Terminé.")]


class TestConfirmation(unittest.IsolatedAsyncioTestCase):

    def setUp(self):
        enregistres.clear()
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.base = Path(dossier.name) / "test.db"
        schema = Path(__file__).resolve().parent.parent / "data" / "schema.sql"
        self.base.touch()
        with closing(ouvrir(self.base)) as cx, cx:
            cx.executescript(schema.read_text(encoding="utf-8"))
            cx.execute("INSERT INTO sites (id, nom) VALUES (1, 'Casablanca')")
            cx.execute("""INSERT INTO utilisateurs (id, prenom, nom, email, mot_de_passe_hash, role, site_id)
                          VALUES (1, 'Imane', 'Test', 'imane@test.ma', 'x', 'utilisateur', 1)""")
        for remplacer in (patch("ai.outils.client_mcp", lambda utilisateur_id: Client(serveur)),
                          patch("ai.journal.chemin_base", return_value=self.base)):
            remplacer.start()
            self.addCleanup(remplacer.stop)

    def journal(self):
        with closing(ouvrir(self.base)) as cx:
            return lister(cx, "SELECT * FROM journal_agent")

    async def lancer(self, reponses):
        """Pose une question à l'agent, qui suit les réponses prévues."""
        with patch("ai.agent.creer_modele", return_value=FauxModele(responses=reponses)):
            self.agent = await creer_agent(IMANE, InMemorySaver())
        return await self.agent.ainvoke({"messages": [("human", "Crée un ticket")]}, CONVERSATION, context=IMANE)

    async def repondre(self, **decision):
        """Reprend l'agent avec la décision de l'utilisateur."""
        return await self.agent.ainvoke(Command(resume=decision), CONVERSATION, context=IMANE)

    async def test_rien_n_est_ecrit_avant_la_confirmation(self):
        etat = await self.lancer(demander("VPN"))
        self.assertEqual(etat["__interrupt__"][0].value,
                         {"outil": "enregistrer_ticket", "parametres": {"titre": "VPN"}})
        self.assertEqual(enregistres, [])
        self.assertEqual(self.journal(), [])

    async def test_accord_enregistre_une_seule_fois(self):
        await self.lancer(demander("VPN"))
        etat = await self.repondre(accepte=True)
        self.assertEqual(enregistres, ["VPN"])
        self.assertEqual(etat["messages"][-1].text, "Terminé.")
        ligne, = self.journal()
        self.assertEqual((ligne["outil"], ligne["statut"], ligne["confirme"]), ("enregistrer_ticket", "succes", 1))

    async def test_refus_n_enregistre_rien(self):
        await self.lancer(demander("VPN"))
        etat = await self.repondre(accepte=False)
        self.assertEqual(enregistres, [])
        self.assertIn("refusé", etat["messages"][2].text)
        ligne, = self.journal()
        self.assertEqual((ligne["statut"], ligne["confirme"]), ("refuse", 0))

    async def test_brouillon_corrige_par_l_utilisateur(self):
        await self.lancer(demander("VPN"))
        await self.repondre(accepte=True, parametres={"titre": "VPN bloqué"})
        self.assertEqual(enregistres, ["VPN bloqué"])
        self.assertEqual(json.loads(self.journal()[0]["parametres"]), {"titre": "VPN bloqué"})

    async def test_refus_du_serveur_note_en_erreur(self):
        await self.lancer(demander("Interdit"))
        etat = await self.repondre(accepte=True)
        self.assertIn("Panne déjà déclarée", etat["messages"][2].text)
        self.assertEqual(self.journal()[0]["statut"], "erreur")

    async def test_brouillon_suivi_de_la_confirmation(self):
        appel = {"name": "preparer_ticket", "args": {}, "id": "1"}
        # Le faux modèle annonce un ticket sans l'enregistrer : le code doit quand même demander l'accord.
        etat = await self.lancer([AIMessage("", tool_calls=[appel]), AIMessage("Ticket créé.")])
        demande = etat["__interrupt__"][0].value
        self.assertEqual(demande["outil"], "enregistrer_ticket")
        self.assertEqual(demande["parametres"]["operation"], "creer")
        self.assertEqual(demande["parametres"]["description"], "Erreur d'authentification")
        self.assertEqual(enregistres, [])
        await self.repondre(accepte=True)
        self.assertEqual(enregistres, ["VPN en panne"])

    def test_echanges_sans_les_outils(self):
        messages = [HumanMessage("Bonjour"), AIMessage("", tool_calls=[{"name": "x", "args": {}, "id": "1"}]),
                    ToolMessage("résultat", tool_call_id="1"), AIMessage("Quel problème ?")]
        self.assertEqual(echanges(messages), [("human", "Bonjour"), ("ai", "Quel problème ?")])

    def test_journal_en_panne_ne_bloque_pas(self):
        with patch("ai.journal.chemin_base", return_value=Path("absent.db")), self.assertLogs(level="ERROR"):
            noter(1, "test", "consulter_tickets", {}, "", "succes", False)


if __name__ == "__main__":
    unittest.main()
