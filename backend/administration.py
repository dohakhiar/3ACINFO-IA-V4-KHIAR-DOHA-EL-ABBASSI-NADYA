"""Administration : comptes et journal de l'agent."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, StringConstraints

from backend.auth import base, exiger_role
from backend.base import lire, lister, modifier
from data.init_db import hacher

router = APIRouter(prefix="/api", tags=["Administration"])

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
MotDePasse = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Role = Literal["utilisateur", "technicien", "administrateur"]

# L'empreinte du mot de passe n'est jamais renvoyée.
COMPTES = """
SELECT u.id, u.prenom, u.nom, u.email, u.role, u.site_id, s.nom AS site, u.actif
FROM utilisateurs u JOIN sites s ON s.id = u.site_id
"""


class NouveauCompte(BaseModel):
    prenom: Nom
    nom: Nom
    email: Email
    mot_de_passe: MotDePasse
    role: Role = "utilisateur"
    site_id: int


class ModificationCompte(BaseModel):
    prenom: Nom | None = None
    nom: Nom | None = None
    email: Email | None = None
    mot_de_passe: MotDePasse | None = None
    role: Role | None = None
    site_id: int | None = None
    actif: bool | None = None


def lire_compte(cx, identifiant):
    compte = lire(cx, COMPTES + " WHERE u.id = ?", (identifiant,))
    if compte is None:
        raise HTTPException(404, "Compte introuvable.")
    compte["actif"] = bool(compte["actif"])
    return compte


@router.get("/utilisateurs")
def lister_comptes(cx=Depends(base), _=Depends(exiger_role("administrateur"))):
    comptes = lister(cx, COMPTES + " ORDER BY u.nom, u.prenom")
    for compte in comptes:
        compte["actif"] = bool(compte["actif"])
    return comptes


@router.post("/utilisateurs", status_code=201)
def creer_compte(corps: NouveauCompte, cx=Depends(base), _=Depends(exiger_role("administrateur"))):
    with cx:
        identifiant = cx.execute(
            "INSERT INTO utilisateurs (prenom, nom, email, mot_de_passe_hash, role, site_id) VALUES (?, ?, ?, ?, ?, ?)",
            (corps.prenom, corps.nom, corps.email, hacher(corps.mot_de_passe), corps.role, corps.site_id)).lastrowid
    return lire_compte(cx, identifiant)


@router.patch("/utilisateurs/{identifiant}")
def modifier_compte(identifiant: int, corps: ModificationCompte, cx=Depends(base),
                    admin=Depends(exiger_role("administrateur"))):
    """Ne modifie que les champs envoyés. actif à false bloque la connexion sans rien supprimer."""
    lire_compte(cx, identifiant)
    champs = corps.model_dump(exclude_unset=True)
    if identifiant == admin["id"] and (champs.get("actif") is False or champs.get("role", "administrateur") != "administrateur"):
        raise HTTPException(409, "Vous ne pouvez pas retirer vos propres droits d'administrateur.")
    if champs.get("mot_de_passe"):
        champs["mot_de_passe_hash"] = hacher(champs["mot_de_passe"])
    champs.pop("mot_de_passe", None)
    with cx:
        modifier(cx, "utilisateurs", identifiant, champs)
    return lire_compte(cx, identifiant)


@router.get("/journal")
def journal_agent(statut: Literal["succes", "erreur", "refuse"] | None = None,
                  limite: Annotated[int, Query(ge=1, le=500)] = 100,
                  cx=Depends(base), _=Depends(exiger_role("administrateur"))):
    """Dernières opérations de l'agent, écrites par la partie de Doha."""
    return lister(cx, """
        SELECT j.id, j.date, u.prenom || ' ' || u.nom AS utilisateur, j.conversation_id,
               j.outil, j.parametres, j.resultat, j.statut, j.confirme
        FROM journal_agent j JOIN utilisateurs u ON u.id = j.utilisateur_id
        WHERE ? IS NULL OR j.statut = ?
        ORDER BY j.id DESC LIMIT ?""", (statut, statut, limite))
