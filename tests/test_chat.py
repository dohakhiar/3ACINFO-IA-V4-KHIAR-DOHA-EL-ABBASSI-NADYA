"""Tests de l'API de l'assistant, avec un faux modèle : python -m pytest tests/test_chat.py"""

import sqlite3

import pytest
from fastapi.testclient import TestClient
from fastmcp import Client, FastMCP
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver

from backend import auth, chat
from backend.main import app
from data.init_db import MOT_DE_PASSE_DEMO, creer_base

DOCUMENT = {"contexte": "[S1] Étape 1\nOuvrir un site web.",
            "sources": [{"numero": 1, "titre": "VPN", "libelle": "PROC-VPN-01"},
                        {"numero": 2, "titre": "Wi-Fi", "libelle": "PROC-WIFI-01"}]}
enregistres = []
serveur = FastMCP("Essai")


@serveur.tool
def enregistrer_ticket(titre: str) -> dict:
    """Crée un ticket."""
    enregistres.append(titre)
    return {"numero": "INC-1", "titre": titre}


class FauxModele(FakeMessagesListChatModel):
    """Donne des réponses prévues d'avance et note ce qu'il reçoit."""
    recus: list = []

    def bind_tools(self, tools, **options):
        return self

    def with_structured_output(self, schema, **options):
        return self

    def _generate(self, messages, *args, **options):
        self.recus.append([m.text for m in messages])
        return super()._generate(messages, *args, **options)


def appel(outil, **parametres):
    return AIMessage("", tool_calls=[{"name": outil, "args": parametres, "id": outil}])


@pytest.fixture
def api(tmp_path, monkeypatch):
    """Donne une fonction api(prenom) qui renvoie un client connecté."""
    chemin = tmp_path / "test.db"
    creer_base(chemin).close()
    enregistres.clear()
    monkeypatch.setattr(auth, "BASE", chemin)
    monkeypatch.setattr("ai.profil.chemin_base", lambda: chemin)
    monkeypatch.setattr("ai.journal.chemin_base", lambda: chemin)
    monkeypatch.setattr("ai.outils.client_mcp", lambda utilisateur_id: Client(serveur))
    monkeypatch.setattr("ai.outils.lire_documentation", lambda question, systeme: DOCUMENT)
    monkeypatch.setattr(chat, "memoire", InMemorySaver())
    monkeypatch.setattr(chat, "en_attente", {})
    monkeypatch.setenv("JWT_SECRET", "x" * 64)
    cx = sqlite3.connect(chemin)
    emails = dict(cx.execute("SELECT prenom, email FROM utilisateurs"))
    cx.close()

    def client(prenom):
        c = TestClient(app)
        r = c.post("/api/connexion", json={"email": emails[prenom], "mot_de_passe": MOT_DE_PASSE_DEMO})
        c.headers["Authorization"] = f"Bearer {r.json()['jeton']}"
        return c

    client.base = chemin
    return client


@pytest.fixture
def modele(monkeypatch):
    """Donne une fonction modele(...) qui prévoit les réponses de l'IA."""
    def prevoir(*reponses):
        faux = FauxModele(responses=list(reponses), recus=[])
        monkeypatch.setattr("ai.agent.creer_modele", lambda: faux)
        return faux
    return prevoir


def demander(client, contenu, conversation_id=None):
    return client.post("/api/chat/messages", json={"contenu": contenu, "conversation_id": conversation_id})


def decider(client, conversation_id, **decision):
    return client.post(f"/api/chat/conversations/{conversation_id}/confirmation", json=decision)


def test_question_et_reponse_conservees(api, modele):
    modele(AIMessage("Quel message d'erreur ?"))
    imane = api("Imane")
    r = demander(imane, "  Mon VPN est en panne  ").json()
    assert r["reponse"]["contenu"] == "Quel message d'erreur ?"
    assert r["confirmation"] is None
    assert imane.get("/api/chat/conversations").json()[0]["titre"] == "Mon VPN est en panne"
    messages = imane.get(f"/api/chat/conversations/{r['conversation_id']}").json()["messages"]
    assert [m["role"] for m in messages] == ["utilisateur", "assistant"]


def test_sources_citees_et_outils(api, modele):
    modele(appel("rechercher_documentation", question="VPN"), AIMessage("Étape 1 [S1]"))
    imane = api("Imane")
    r = demander(imane, "Mon VPN est en panne").json()
    assert [s["numero"] for s in r["reponse"]["sources"]] == [1]
    assert r["reponse"]["outils"] == [
        {"nom": "rechercher_documentation", "reussi": True, "resultat": "PROC-VPN-01\nPROC-WIFI-01"}]
    relu = imane.get(f"/api/chat/conversations/{r['conversation_id']}").json()["messages"][1]
    assert relu["sources"] == r["reponse"]["sources"]


def test_confirmation_acceptee(api, modele):
    modele(appel("enregistrer_ticket", titre="VPN"), AIMessage("Ticket INC-1 créé."))
    imane = api("Imane")
    r = demander(imane, "Ouvrez un ticket").json()
    numero = r["conversation_id"]
    assert r["reponse"] is None
    assert r["confirmation"] == {"outil": "enregistrer_ticket", "parametres": {"titre": "VPN"}, "priorite": None}
    assert enregistres == []
    # Après un rechargement de la page, la demande est toujours là.
    assert imane.get(f"/api/chat/conversations/{numero}").json()["confirmation"] == r["confirmation"]

    r = decider(imane, numero, accepte=True).json()
    assert enregistres == ["VPN"]
    assert r["reponse"]["contenu"] == "Ticket INC-1 créé."
    assert r["confirmation"] is None
    assert decider(imane, numero, accepte=True).status_code == 409
    assert enregistres == ["VPN"]

    cx = sqlite3.connect(api.base)
    lignes = cx.execute("SELECT conversation_id, statut, confirme FROM journal_agent").fetchall()
    cx.close()
    assert lignes == [(numero, "succes", 1)]


def test_priorite_prevue_affichee(api, modele):
    modele(appel("enregistrer_ticket", operation="creer", titre="VPN", service="VPN", impact=1, urgence=3))
    confirmation = demander(api("Imane"), "Ouvrez un ticket").json()["confirmation"]
    assert confirmation["priorite"]["priorite"] == "P2"


def test_confirmation_corrigee_ou_refusee(api, modele):
    imane = api("Imane")
    modele(appel("enregistrer_ticket", titre="VPN"), AIMessage("Fait."))
    numero = demander(imane, "Ouvrez un ticket").json()["conversation_id"]
    decider(imane, numero, accepte=True, parametres={"titre": "VPN bloqué"})
    assert enregistres == ["VPN bloqué"]

    modele(appel("enregistrer_ticket", titre="Autre"), AIMessage("D'accord."))
    demander(imane, "Encore un ticket", numero)
    assert decider(imane, numero, accepte=False).json()["reponse"]["contenu"] == "D'accord."
    assert enregistres == ["VPN bloqué"]


def test_question_refusee_pendant_une_confirmation(api, modele):
    modele(appel("enregistrer_ticket", titre="VPN"))
    imane = api("Imane")
    numero = demander(imane, "Ouvrez un ticket").json()["conversation_id"]
    assert demander(imane, "Autre chose", numero).status_code == 409


def test_conversation_privee(api, modele):
    modele(appel("enregistrer_ticket", titre="VPN"))
    numero = demander(api("Imane"), "Ouvrez un ticket").json()["conversation_id"]
    reda = api("Reda")
    assert reda.get("/api/chat/conversations").json() == []
    assert reda.get(f"/api/chat/conversations/{numero}").status_code == 404
    assert demander(reda, "Bonjour", numero).status_code == 404
    assert decider(reda, numero, accepte=True).status_code == 404
    assert enregistres == []


def test_contexte_relu_apres_un_redemarrage(api, modele, monkeypatch):
    modele(AIMessage("Quel message ?"))
    imane = api("Imane")
    numero = demander(imane, "Mon VPN est en panne").json()["conversation_id"]
    monkeypatch.setattr(chat, "memoire", InMemorySaver())
    faux = modele(AIMessage("D'accord."))
    demander(imane, "Erreur 403", numero)
    assert faux.recus[0][1:] == ["Mon VPN est en panne", "Quel message ?", "Erreur 403"]


def test_assistant_indisponible(api, monkeypatch):
    def en_panne():
        raise RuntimeError("clé secrète 123")
    monkeypatch.setattr("ai.agent.creer_modele", en_panne)
    imane = api("Imane")
    r = demander(imane, "Bonjour")
    assert r.status_code == 503
    assert "secrète" not in r.text
    assert imane.get("/api/chat/conversations").json() == []


def test_trop_de_demandes(api, monkeypatch):
    class LimiteAtteinte(Exception):
        status_code = 429

    def refuser():
        raise LimiteAtteinte
    monkeypatch.setattr("ai.agent.creer_modele", refuser)
    assert demander(api("Imane"), "Bonjour").status_code == 429


def test_message_vide_refuse(api):
    assert demander(api("Imane"), "   ").status_code == 422