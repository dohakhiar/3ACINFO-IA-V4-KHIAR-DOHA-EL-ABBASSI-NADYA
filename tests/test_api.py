"""Tests de l'API hors assistant : python -m pytest tests/test_api.py"""

import shutil
import sqlite3

import numpy as np
import pytest
from fastapi.testclient import TestClient

from ai import pipeline
from ai.ingestion import CORPUS_PAR_DEFAUT
from backend import auth, documents
from backend.main import app
from data.init_db import MOT_DE_PASSE_DEMO, creer_base


class EncodeurFactice:
    """Remplace le modèle d'embeddings, trop lourd pour ces tests."""

    def encode(self, textes, convert_to_numpy=True):
        return np.array([[len(t), t.count("e") + 1, 1.0] for t in textes], dtype=float)


@pytest.fixture(scope="module")
def modele_base(tmp_path_factory):
    chemin = tmp_path_factory.mktemp("base") / "modele.db"
    creer_base(chemin).close()
    return chemin


@pytest.fixture
def api(tmp_path, monkeypatch, modele_base):
    """Donne une fonction api(prenom) qui renvoie un client connecté."""
    base = tmp_path / "test.db"
    shutil.copy(modele_base, base)
    monkeypatch.setattr(auth, "BASE", base)
    monkeypatch.setenv("JWT_SECRET", "x" * 64)
    emails = dict(sqlite3.connect(base).execute("SELECT prenom, email FROM utilisateurs"))

    def client(prenom=None):
        c = TestClient(app)
        if prenom:
            r = c.post("/api/connexion", json={"email": emails[prenom], "mot_de_passe": MOT_DE_PASSE_DEMO})
            c.headers["Authorization"] = f"Bearer {r.json()['jeton']}"
        return c

    client.base = base
    return client


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    dossier = tmp_path / "corpus"
    shutil.copytree(CORPUS_PAR_DEFAUT, dossier)
    monkeypatch.setattr(documents, "CORPUS", dossier)
    monkeypatch.setattr(documents, "DONNEES", tmp_path / "data")
    monkeypatch.setattr(pipeline, "charger_encodeur", EncodeurFactice)
    return dossier


def ticket(**champs):
    return {"titre": "VPN en erreur", "description": "Erreur 809", "categorie_id": 2, "service_id": 2,
            "equipement": "PC-001", "impact": 1, "urgence": 3, **champs}


# ---------- Accès ----------

def test_toutes_les_routes_exigent_une_connexion(api):
    client = api()
    for chemin, methodes in app.openapi()["paths"].items():
        if chemin == "/api/connexion" or chemin.startswith("/api/chat"):
            continue
        for methode in methodes:
            assert client.request(methode, chemin.replace("{", "").replace("}", "")).status_code == 401, chemin


def test_un_utilisateur_ne_voit_que_ses_tickets(api):
    imane = api("Imane")
    assert {t["demandeur"] for t in imane.get("/api/tickets").json()} == {"Imane Tazi"}
    assert imane.get("/api/tickets/INC-1042").status_code == 404
    assert imane.post("/api/tickets/INC-1042/commentaires", json={"contenu": "x"}).status_code == 404
    assert imane.post("/api/tickets/INC-1038/statut", json={"statut": "cloture"}).status_code == 404
    assert imane.get("/api/tickets/statistiques").json()["total"] == 1
    assert api("Reda").get("/api/tickets/inc-1042").json()["interventions"]


def test_roles(api):
    imane, hamza = api("Imane"), api("Hamza")
    for client in (imane, hamza):
        assert client.get("/api/utilisateurs").status_code == 403
        assert client.get("/api/journal").status_code == 403
        assert client.patch("/api/equipements/PC-001", json={"etat": "en_panne"}).status_code == 403
    assert imane.get("/api/documents").status_code == 403
    assert imane.post("/api/tickets/INC-1043/prise-en-charge").status_code == 403


# ---------- Tickets ----------

def test_creation_et_persistance(api):
    r = api("Imane").post("/api/tickets", json=ticket())
    assert r.status_code == 201
    cree = r.json()
    assert (cree["priorite"], cree["statut"], cree["equipement"]) == ("P2", "ouvert", "PC-001")
    # Nouvelle connexion à la base : le ticket subsiste, avec l'échéance de 8 h de la matrice.
    heures = sqlite3.connect(api.base).execute(
        "SELECT (julianday(date_echeance) - julianday(date_creation)) * 24 FROM tickets WHERE numero = ?",
        (cree["numero"],)).fetchone()[0]
    assert heures == pytest.approx(8, abs=0.01)


@pytest.mark.parametrize("champs, code", [
    ({"equipement": "PC-002"}, 404),     # attribué à Reda
    ({"equipement": "PC-999"}, 404),
    ({"impact": 4}, 422),
    ({"service_id": 99}, 404),
    ({"categorie_id": 99}, 422),
    ({"titre": "   "}, 422),
])
def test_creation_refusee(api, champs, code):
    imane = api("Imane")
    r = imane.post("/api/tickets", json=ticket(**champs))
    assert r.status_code == code
    assert isinstance(r.json()["detail"], str)
    assert len(imane.get("/api/tickets").json()) == 1


def test_doublon_d_incident(api):
    imane = api("Imane")
    messagerie = ticket(service_id=3, categorie_id=3)
    r = imane.post("/api/tickets", json=messagerie)
    assert r.status_code == 409 and "PAN-204" in r.json()["detail"]
    assert imane.post("/api/tickets", json={**messagerie, "incident": "PAN-205"}).status_code == 422
    assert imane.post("/api/tickets", json={**messagerie, "incident": "PAN-204"}).json()["incident"] == "PAN-204"
    assert imane.post("/api/tickets", json={**messagerie, "ignorer_incident": True}).json()["incident"] is None


def test_cycle_de_vie(api):
    imane, hamza, leila = api("Imane"), api("Hamza"), api("Leila")
    url = "/api/tickets/" + imane.post("/api/tickets", json=ticket()).json()["numero"]
    assert hamza.post(url + "/interventions", json={"contenu": "x"}).status_code == 403  # pas encore affecté
    assert hamza.post(url + "/prise-en-charge").json()["statut"] == "en_cours"
    assert leila.post(url + "/prise-en-charge").status_code == 409
    assert leila.post(url + "/affectation", json={"technicien_id": 14}).status_code == 403
    assert hamza.post(url + "/interventions", json={"contenu": "Profil VPN recréé"}).status_code == 201
    assert imane.post(url + "/statut", json={"statut": "resolu", "commentaire": "x"}).status_code == 403
    assert hamza.post(url + "/statut", json={"statut": "resolu"}).status_code == 422
    assert hamza.post(url + "/statut", json={"statut": "resolu", "commentaire": "Profil recréé"}).json()["date_resolution"]
    assert imane.post(url + "/statut", json={"statut": "cloture"}).json()["date_cloture"]
    assert imane.post(url + "/commentaires", json={"contenu": "x"}).status_code == 409
    fiche = imane.post(url + "/statut", json={"statut": "rouvert", "commentaire": "Ça recommence"}).json()
    assert [i["type"] for i in fiche["interventions"]] == [
        "commentaire", "prise_en_charge", "intervention", "resolution", "cloture", "reouverture"]


def test_delai_de_reouverture_et_transition(api):
    r = api("Hajar").post("/api/tickets/INC-1021/statut", json={"statut": "rouvert"})
    assert (r.status_code, r.json()["detail"]) == (409, "Délai de réouverture dépassé.")
    r = api("Samir").post("/api/tickets/INC-1042/statut", json={"statut": "en_cours"})
    assert (r.status_code, r.json()["detail"]) == (409, "Transition de statut non autorisée.")
    # Une transition refusée ne laisse aucune trace dans le fil.
    assert "Ticket pris en charge." not in [
        i["contenu"] for i in api("Samir").get("/api/tickets/INC-1042").json()["interventions"][1:]]


def test_reouverture_fixe_une_nouvelle_echeance(api):
    def heures_restantes():
        return sqlite3.connect(api.base).execute(
            "SELECT (julianday(date_echeance) - julianday('now')) * 24 FROM tickets WHERE numero = 'INC-1042'").fetchone()[0]

    assert heures_restantes() < 0  # créé il y a une semaine, clôturé hier
    fiche = api("Reda").post("/api/tickets/INC-1042/statut", json={"statut": "rouvert"}).json()
    assert (fiche["priorite"], fiche["en_retard"]) == ("P2", False)
    assert heures_restantes() == pytest.approx(8, abs=0.05)
    # Réévaluer ensuite la priorité ne ramène pas l'échéance à la date de création.
    fiche = api("Hamza").patch("/api/tickets/INC-1042/priorite", json={"impact": 3, "urgence": 3}).json()
    assert (fiche["priorite"], fiche["en_retard"]) == ("P1", False)
    assert heures_restantes() == pytest.approx(4, abs=0.05)


def test_affectation_et_priorite(api):
    samir = api("Samir")
    assert samir.post("/api/tickets/INC-1043/affectation", json={"technicien_id": 1}).status_code == 422
    assert samir.post("/api/tickets/INC-1043/affectation", json={"technicien_id": 13}).json()["technicien"] == "Hamza Rami"
    r = api("Hamza").patch("/api/tickets/INC-1043/priorite", json={"impact": 3, "urgence": 3})
    assert r.json()["priorite"] == "P1"


def test_file_triee_et_filtres(api):
    hamza = api("Hamza")
    file = hamza.get("/api/tickets").json()
    assert len(file) == 25
    assert file == sorted(file, key=lambda t: (t["priorite"], t["date_echeance"]))
    assert {t["technicien"] for t in hamza.get("/api/tickets?affectation=moi").json()} == {"Hamza Rami"}
    assert [t["numero"] for t in hamza.get("/api/tickets?recherche=casque").json()] == ["INC-1043"]
    stats = hamza.get("/api/tickets/statistiques").json()
    assert [sum(l["total"] for l in stats[k]) for k in ("par_statut", "par_priorite", "par_categorie")] == [25] * 3


# ---------- Parc, services et incidents ----------

def test_parc(api):
    imane, samir = api("Imane"), api("Samir")
    codes = [e["code"] for e in imane.get("/api/equipements").json()]
    assert codes[:2] == ["PC-001", "TEL-001"] and "IMP-002" in codes and "PC-002" not in codes and "IMP-003" not in codes
    assert len(imane.get("/api/equipements/PC-001").json()["logiciels"]) == 4
    assert imane.get("/api/equipements/PC-002").status_code == 404
    nouveau = {"code": "PC-050", "type": "ordinateur", "modele": "Portable", "site_id": 1, "utilisateur_id": 1}
    assert samir.post("/api/equipements", json=nouveau).status_code == 201
    assert samir.post("/api/equipements", json=nouveau).status_code == 409
    assert samir.patch("/api/equipements/PC-050", json={"etat": "en_panne"}).json()["utilisateur_id"] == 1
    assert samir.patch("/api/equipements/PC-050", json={"modele": None}).status_code == 422


def test_services_et_incidents(api):
    imane, hamza = api("Imane"), api("Hamza")
    etats = {s["nom"]: s["etat"] for s in imane.get("/api/services").json()}
    assert etats["Messagerie"] == "panne" and etats["VPN"] == "operationnel"
    en_cours = imane.get("/api/incidents?statut=en_cours&site_id=1").json()
    assert [i["numero"] for i in en_cours] == ["PAN-204"]
    assert imane.get("/api/incidents?au=2000-01-01").json() == []
    corps = {"titre": "Panne VPN", "description": "Passerelle", "service_id": 2, "gravite": "panne"}
    assert imane.post("/api/incidents", json=corps).status_code == 403
    numero = hamza.post("/api/incidents", json=corps).json()["numero"]
    assert "panne" in [s["etat"] for s in imane.get("/api/services").json() if s["nom"] == "VPN"]
    assert hamza.post(f"/api/incidents/{numero}/resolution").json()["statut"] == "resolu"
    assert hamza.post(f"/api/incidents/{numero}/resolution").status_code == 409


# ---------- Comptes ----------

def test_comptes(api):
    samir, imane = api("Samir"), api("Imane")
    comptes = samir.get("/api/utilisateurs")
    assert len(comptes.json()) == 16 and "scrypt" not in comptes.text
    corps = {"prenom": "Test", "nom": "Essai", "email": "Test@resolvit.example", "mot_de_passe": "Provisoire1", "site_id": 1}
    assert samir.post("/api/utilisateurs", json=corps).status_code == 201
    connexion = {"email": corps["email"], "mot_de_passe": corps["mot_de_passe"]}
    assert api().post("/api/connexion", json=connexion).status_code == 200
    # Un compte désactivé perd l'accès tout de suite, même avec un jeton valide.
    assert samir.patch("/api/utilisateurs/1", json={"actif": False}).json()["actif"] is False
    assert imane.get("/api/tickets").status_code == 401
    assert samir.patch("/api/utilisateurs/16", json={"role": "utilisateur"}).status_code == 409


# ---------- Documents ----------

PROCEDURE = "Procédure test\nRéférence : {ref}\nVersion : {v}\nType : Dépannage\nCatégorie : VPN\n\nÉtape 1 - Essai\nContenu"


def envoyer(client, nom, texte):
    return client.post("/api/documents", files={"fichier": (nom, texte.encode())})


def test_reindexation_et_liste(api, corpus):
    hamza = api("Hamza")
    assert hamza.post("/api/documents/reindexation").json()["documents"] == 14
    liste = hamza.get("/api/documents").json()
    assert len(liste) == 14
    assert [(d["version"], d["statut"]) for d in liste if d["reference"] == "PROC-VPN-01"] == [
        ("2.0", "actif"), ("1.0", "obsolete")]


def test_import_remplace_l_ancienne_version(api, corpus):
    hamza = api("Hamza")
    r = envoyer(hamza, "../vpn v3.txt", PROCEDURE.format(ref="PROC-VPN-01", v="3.0"))
    assert r.status_code == 201
    assert (r.json()["statut"], r.json()["fichier"], r.json()["ajoute_par"]) == ("actif", "vpn_v3.txt", "Hamza Rami")
    statuts = {d["version"]: d["statut"] for d in hamza.get("/api/documents").json() if d["reference"] == "PROC-VPN-01"}
    assert statuts == {"3.0": "actif", "2.0": "obsolete", "1.0": "obsolete"}
    assert (corpus / "depannage_vpn_windows_obsolete.docx").is_file()
    assert envoyer(hamza, "autre.txt", PROCEDURE.format(ref="PROC-VPN-01", v="2.5")).status_code == 409


def test_imports_refuses(api, corpus):
    hamza = api("Hamza")
    avant = sorted(p.name for p in corpus.iterdir())
    assert envoyer(hamza, "script.exe", "x").status_code == 415
    r = envoyer(hamza, "sans_entete.txt", "Bonjour")
    assert r.status_code == 422 and "Référence" in r.json()["detail"]
    assert envoyer(hamza, "faux.pdf", "pas un pdf").status_code == 422
    assert sorted(p.name for p in corpus.iterdir()) == avant


def test_echec_d_indexation_annule_l_import(api, corpus, monkeypatch):
    def echouer():
        raise RuntimeError("modèle absent")
    monkeypatch.setattr(pipeline, "charger_encodeur", echouer)
    avant = sorted(p.name for p in corpus.iterdir())
    assert envoyer(api("Hamza"), "vpn3.txt", PROCEDURE.format(ref="PROC-VPN-01", v="3.0")).status_code == 503
    assert sorted(p.name for p in corpus.iterdir()) == avant


def test_retrait(api, corpus):
    hamza, samir = api("Hamza"), api("Samir")
    hamza.post("/api/documents/reindexation")
    charte = next(d for d in hamza.get("/api/documents").json() if d["reference"] == "CHARTE-01")
    url = f"/api/documents/{charte['id']}/retrait"
    assert hamza.post(url).status_code == 403
    assert samir.post(url).json()["statut"] == "obsolete"
    assert samir.post(url).status_code == 409
