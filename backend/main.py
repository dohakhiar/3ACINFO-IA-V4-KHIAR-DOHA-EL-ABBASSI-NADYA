"""Application FastAPI : python -m uvicorn backend.main:app --reload"""

from fastapi import Depends, FastAPI

from backend import chat
from backend.auth import utilisateur_courant

app = FastAPI(title="ResolvIT")

app.include_router(chat.router)
# Nadya ajoute ici ses routes : connexion, tickets, parc, documents.


@app.get("/api/moi", tags=["Compte"])
def moi(utilisateur=Depends(utilisateur_courant)):
    return utilisateur
