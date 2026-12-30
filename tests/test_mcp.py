"""Tests du serveur MCP : un vrai serveur est lancé, avec une base temporaire."""

import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from fastmcp import Client  # noqa: E402
from fastmcp.client.transports import StreamableHttpTransport  # noqa: E402
from fastmcp.exceptions import ToolError  # noqa: E402

from data.init_db import creer_base  # noqa: E402

CLE = "cle-de-test"
IMANE, REDA, LINA, HAJAR, NORA = 1, 2, 3, 7, 11
VPN = {"operation": "creer", "titre": "Essai", "description": "Essai",
       "categorie": "VPN", "service": "VPN", "impact": 1, "urgence": 3}
MESSAGERIE = {**VPN, "categorie": "Messagerie", "service": "Messagerie"}


def port_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class TestServeurMCP(unittest.TestCase):

    # ---------- Préparation ----------

    @classmethod
    def setUpClass(cls):
        """Crée une base temporaire et lance le serveur, une fois pour tous les tests."""
        cls.dossier = tempfile.TemporaryDirectory()
        base = Path(cls.dossier.name) / "test.db"
        creer_base(base).close()
        port = port_libre()
        cls.url = f"http://127.0.0.1:{port}/mcp"
        reglages = {**os.environ, "DATABASE_URL": f"sqlite:///{base}", "MCP_SERVER_URL": cls.url,
                    "MCP_CLE": CLE, "PYTHONIOENCODING": "utf-8"}
        cls.serveur = subprocess.Popen([sys.executable, "-m", "mcp_server.serveur"], cwd=RACINE, env=reglages,
                                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL)       
        for _ in range(150):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=1).close()
                return
            except OSError:
                time.sleep(0.2)
        cls.tearDownClass()
        raise RuntimeError("Le serveur MCP n'a pas démarré.")

    @classmethod
    def tearDownClass(cls):
        cls.serveur.terminate()
        cls.serveur.wait()
        cls.dossier.cleanup()

    def appeler(self, utilisateur, outil, cle=CLE, **parametres):
        async def appel():
            entetes = {"X-MCP-Cle": cle, "X-Utilisateur-Id": str(utilisateur)}
            async with Client(StreamableHttpTransport(self.url, headers=entetes)) as client:
                return (await client.call_tool(outil, parametres)).structured_content
        reponse = asyncio.run(appel())
        return reponse.get("result", reponse)

    def verifier_refus(self, message, utilisateur, outil, **parametres):
        with self.assertRaisesRegex(ToolError, message):
            self.appeler(utilisateur, outil, **parametres)

    # ---------- Sécurité ----------

    def test_mauvaise_cle_refusee(self):
        self.verifier_refus("Accès refusé", IMANE, "consulter_tickets", cle="mauvaise")

    def test_utilisateur_inconnu_refuse(self):
        self.verifier_refus("inconnu", 999, "consulter_tickets")

    def test_tickets_des_autres_inaccessibles(self):
        self.verifier_refus("introuvable", IMANE, "consulter_tickets", numero="INC-1042")
        self.verifier_refus("introuvable", IMANE, "enregistrer_ticket", operation="cloturer", numero="INC-1042")
        numeros = {t["numero"] for t in self.appeler(NORA, "consulter_tickets")}
        self.assertEqual(numeros, {"INC-1024", "INC-1034"})

    def test_ordinateur_des_autres_invisible(self):
        codes = {e["identifiant"] for e in self.appeler(IMANE, "rechercher_actifs_incidents", objet="equipement")}
        self.assertIn("PC-001", codes)
        self.assertNotIn("PC-002", codes)

    # ---------- Lecture ----------

    def test_priorite(self):
        resultat = self.appeler(IMANE, "evaluer_priorite", service="VPN", impact=1, urgence=3)
        self.assertEqual((resultat["priorite"], resultat["delai_heures"]), ("P2", 8))

    def test_valeurs_invalides_refusees(self):
        self.verifier_refus("Valeurs possibles", IMANE, "evaluer_priorite", service="Cafetière", impact=1, urgence=1)
        self.verifier_refus("impact", IMANE, "evaluer_priorite", service="VPN", impact=5, urgence=1)

    def test_pannes_du_site(self):
        pannes = self.appeler(HAJAR, "rechercher_actifs_incidents", objet="incident")
        self.assertEqual([p["identifiant"] for p in pannes], ["PAN-204"])

    def test_historique(self):
        ticket = self.appeler(REDA, "consulter_tickets", numero="INC-1042")[0]
        self.assertEqual([h["type"] for h in ticket["historique"]], ["prise_en_charge", "resolution", "cloture"])

    # ---------- Écriture ----------

    def test_creation_puis_lecture(self):
        cree = self.appeler(IMANE, "enregistrer_ticket", **VPN, equipement="PC-001")
        self.assertEqual((cree["statut"], cree["priorite"]), ("ouvert", "P2"))
        relu = self.appeler(IMANE, "consulter_tickets", numero=cree["numero"])[0]
        self.assertEqual(relu["equipement"], "PC-001")

    def test_creation_incomplete(self):
        self.verifier_refus("manquantes : description", IMANE, "enregistrer_ticket", operation="creer", titre="VPN")

    def test_equipement_d_un_autre(self):
        self.verifier_refus("non attribué", IMANE, "enregistrer_ticket", **VPN, equipement="PC-002")

    def test_equipement_partage_du_site_seulement(self):
        self.appeler(IMANE, "enregistrer_ticket", **VPN, equipement="IMP-001")
        self.verifier_refus("non attribué", IMANE, "enregistrer_ticket", **VPN, equipement="IMP-003")

    def test_creation_notee_dans_l_historique(self):
        numero = self.appeler(IMANE, "enregistrer_ticket", **VPN)["numero"]
        historique = self.appeler(IMANE, "consulter_tickets", numero=numero)[0]["historique"]
        self.assertEqual([ligne["contenu"] for ligne in historique], ["Ticket créé avec l'assistant."])

    def test_panne_deja_declaree(self):
        self.verifier_refus("déjà déclarée : PAN-204", HAJAR, "enregistrer_ticket", **MESSAGERIE)
        cree = self.appeler(HAJAR, "enregistrer_ticket", **MESSAGERIE, incident="PAN-204")
        relu = self.appeler(HAJAR, "consulter_tickets", numero=cree["numero"])[0]
        self.assertEqual(relu["incident"], "PAN-204")

    def test_vie_d_un_ticket(self):
        numero = self.appeler(LINA, "enregistrer_ticket", **VPN)["numero"]
        modifier = {"utilisateur": LINA, "outil": "enregistrer_ticket", "numero": numero}
        self.assertEqual(self.appeler(**modifier, operation="completer", commentaire="Encore")["statut"], "ouvert")
        self.assertEqual(self.appeler(**modifier, operation="cloturer")["statut"], "cloture")
        self.verifier_refus("déjà clôturé", LINA, "enregistrer_ticket", operation="cloturer", numero=numero)
        self.assertEqual(self.appeler(**modifier, operation="rouvrir", commentaire="Revenu")["statut"], "rouvert")

    def test_reouverture_trop_tardive(self):
        self.verifier_refus("Délai de réouverture", HAJAR, "enregistrer_ticket",
                            operation="rouvrir", numero="INC-1021", commentaire="Encore")
        ticket = self.appeler(HAJAR, "consulter_tickets", numero="INC-1021")[0]
        self.assertEqual(ticket["statut"], "cloture")


if __name__ == "__main__":
    unittest.main()