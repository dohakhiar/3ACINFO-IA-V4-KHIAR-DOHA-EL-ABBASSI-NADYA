import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from backend import auth
from data.init_db import MOT_DE_PASSE_DEMO, creer_base


@pytest.fixture
def client(tmp_path, monkeypatch):
    base = tmp_path / "test.db"
    creer_base(base).close()
    monkeypatch.setattr(auth, "BASE", base)
    monkeypatch.setenv("JWT_SECRET", "x" * 64)
    app = FastAPI()
    app.include_router(auth.router)
    app.get("/moi")(lambda u=Depends(auth.utilisateur_courant): u)
    app.get("/admin")(lambda u=Depends(auth.exiger_role("administrateur")): u)
    return TestClient(app)


def connecter(client, email="imane.tazi@resolvit.example", mdp=MOT_DE_PASSE_DEMO):
    return client.post("/api/connexion", json={"email": email, "mot_de_passe": mdp})


def test_connexion_et_format(client):
    entete = {"Authorization": f"Bearer {connecter(client).json()['jeton']}"}
    moi = client.get("/moi", headers=entete).json()
    assert set(moi) == {"id", "prenom", "nom", "role", "site_id"}
    assert moi["prenom"] == "Imane"
    assert client.get("/admin", headers=entete).status_code == 403


def test_refus(client):
    assert connecter(client, mdp="faux").status_code == 401
    assert client.get("/moi").status_code == 401
    assert client.get("/moi", headers={"Authorization": "Bearer faux"}).status_code == 401
