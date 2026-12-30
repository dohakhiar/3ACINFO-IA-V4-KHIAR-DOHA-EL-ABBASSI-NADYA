"""Application FastAPI : python -m uvicorn backend.main:app --reload"""

from fastapi import Depends, FastAPI

from backend import administration, auth, chat, documents, erreurs, parc, tickets
from backend.auth import utilisateur_courant

app = FastAPI(title="ResolvIT")
erreurs.installer(app)

app.include_router(chat.router)
for module in (auth, tickets, parc, documents, administration):
    app.include_router(module.router)


@app.get("/api/moi", tags=["Compte"])
def moi(utilisateur=Depends(utilisateur_courant)):
    return utilisateur
