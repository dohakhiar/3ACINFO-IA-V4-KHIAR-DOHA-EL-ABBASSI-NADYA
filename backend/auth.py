"""Connexion et rôles.

La page de connexion envoie l'email et le mot de passe à POST /api/connexion et
reçoit un jeton signé, valable 8 heures. Chaque route le vérifie avec
Depends(utilisateur_courant), au format décrit dans docs/contrats.md.
"""

import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from backend.base import chemin_base, lire, ouvrir
from data.init_db import hacher, verifier

BASE = chemin_base()
DUREE_JETON = timedelta(hours=8)
ALGORITHME = "HS256"
# Vérifiée quand l'email est inconnu : le temps de réponse ne révèle pas les comptes.
EMPREINTE_FACTICE = hacher("compte inexistant")

router = APIRouter(prefix="/api", tags=["Compte"])
porteur = HTTPBearer(auto_error=False)


class Identifiants(BaseModel):
    email: str
    mot_de_passe: str


def base():
    """Donne à une route une connexion à la base, fermée après la réponse."""
    try:
        cx = ouvrir(BASE)
    except FileNotFoundError as erreur:
        raise HTTPException(503, "Base de données absente. Lancez python data/init_db.py.") from erreur
    try:
        yield cx
    finally:
        cx.close()


def secret():
    valeur = os.getenv("JWT_SECRET", "")
    if len(valeur) < 32:
        raise HTTPException(503, "JWT_SECRET doit contenir au moins 32 caractères dans le fichier .env.")
    return valeur


@router.post("/connexion")
def connexion(identifiants: Identifiants, cx=Depends(base)):
    """Vérifie les identifiants et renvoie le jeton à joindre aux requêtes."""
    cle = secret()
    compte = lire(cx, "SELECT id, mot_de_passe_hash, actif FROM utilisateurs WHERE email = ?",
                  (identifiants.email.strip().lower(),))
    correct = verifier(identifiants.mot_de_passe, compte["mot_de_passe_hash"] if compte else EMPREINTE_FACTICE)
    if not (compte and correct and compte["actif"]):
        raise HTTPException(401, "Email ou mot de passe incorrect.")
    contenu = {"sub": str(compte["id"]), "exp": datetime.now(timezone.utc) + DUREE_JETON}
    return {"jeton": jwt.encode(contenu, cle, algorithm=ALGORITHME), "type": "bearer"}


def utilisateur_courant(acces: HTTPAuthorizationCredentials | None = Depends(porteur), cx=Depends(base)):
    """Identifie l'appelant. Le rôle est relu en base, jamais dans le jeton."""
    refus = HTTPException(401, "Connexion requise ou expirée.", headers={"WWW-Authenticate": "Bearer"})
    if acces is None:
        raise refus
    try:
        contenu = jwt.decode(acces.credentials, secret(), algorithms=[ALGORITHME],
                             options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError as erreur:
        raise refus from erreur
    utilisateur = lire(cx, "SELECT id, prenom, nom, role, site_id FROM utilisateurs WHERE id = ? AND actif = 1",
                       (contenu["sub"],))
    if utilisateur is None:
        raise refus
    return utilisateur


def exiger_role(*roles):
    """Réserve une route à certains rôles : Depends(exiger_role("administrateur"))."""
    def controler(utilisateur=Depends(utilisateur_courant)):
        if utilisateur["role"] not in roles:
            raise HTTPException(403, "Votre rôle ne permet pas cette action.")
        return utilisateur
    return controler
