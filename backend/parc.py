"""Parc, services et incidents en cours."""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, StringConstraints

from backend.auth import base, exiger_role, utilisateur_courant
from backend.base import lire, lister, modifier

router = APIRouter(prefix="/api", tags=["Parc, services et incidents"])

Nom = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, pattern=r"^[A-Za-z]+-\d{3,}$")]
Systeme = Literal["Windows 11", "macOS", "Ubuntu 24.04", "Android"]
TypeEquipement = Literal["ordinateur", "telephone", "imprimante", "borne_wifi", "serveur"]
Etat = Literal["en_service", "en_panne", "en_maintenance"]

EQUIPEMENTS = """
SELECT e.id, e.code, e.type, e.modele, e.systeme, e.adresse_ip, e.emplacement, e.etat,
       e.site_id, s.nom AS site, e.utilisateur_id, u.prenom || ' ' || u.nom AS utilisateur
FROM equipements e
JOIN sites s ON s.id = e.site_id
LEFT JOIN utilisateurs u ON u.id = e.utilisateur_id
"""

INCIDENTS = """
SELECT i.id, i.numero, i.titre, i.description, i.service_id, s.nom AS service,
       i.site_id, COALESCE(si.nom, 'Tous les sites') AS site, i.gravite, i.statut, i.date_debut, i.date_fin
FROM incidents i
JOIN services s ON s.id = i.service_id
LEFT JOIN sites si ON si.id = i.site_id
"""


class NouvelEquipement(BaseModel):
    code: Code
    type: TypeEquipement
    modele: Nom
    systeme: Systeme | None = None
    adresse_ip: str | None = None
    emplacement: str | None = None
    etat: Etat = "en_service"
    site_id: int
    utilisateur_id: int | None = None   # vide : équipement partagé


class ModificationEquipement(BaseModel):
    modele: Nom | None = None
    systeme: Systeme | None = None
    adresse_ip: str | None = None
    emplacement: str | None = None
    etat: Etat | None = None
    site_id: int | None = None
    utilisateur_id: int | None = None


class NouveauService(BaseModel):
    nom: Nom
    criticite: Literal[1, 2, 3]


class ModificationService(BaseModel):
    nom: Nom | None = None
    criticite: Literal[1, 2, 3] | None = None


class NouvelIncident(BaseModel):
    titre: Nom
    description: Nom
    service_id: int
    site_id: int | None = None          # vide : tous les sites
    gravite: Literal["degrade", "panne"]


# ---------- Listes des formulaires ----------

@router.get("/referentiels")
def referentiels(cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Listes utiles aux écrans : sites, services, catégories, priorités, statuts, techniciens."""
    listes = {
        "sites": lister(cx, "SELECT id, nom FROM sites ORDER BY nom"),
        "services": lister(cx, "SELECT id, nom, criticite FROM services ORDER BY nom"),
        "categories": lister(cx, "SELECT id, nom FROM categories ORDER BY nom"),
        "priorites": lister(cx, "SELECT code, libelle, delai_heures FROM priorites ORDER BY code"),
        "statuts": lister(cx, "SELECT code, libelle FROM statuts"),
        "techniciens": [],
    }
    if utilisateur["role"] != "utilisateur":
        listes["techniciens"] = lister(cx, "SELECT id, prenom, nom, site_id FROM utilisateurs "
                                           "WHERE role = 'technicien' AND actif = 1 ORDER BY nom")
    return listes


# ---------- Équipements ----------

def equipement_visible(cx, code, utilisateur):
    """Un utilisateur voit ses équipements et ceux, partagés, de son site."""
    equipement = lire(cx, EQUIPEMENTS + " WHERE e.code = ?", (code.strip().upper(),))
    if equipement is None or (
        utilisateur["role"] == "utilisateur"
        and equipement["utilisateur_id"] != utilisateur["id"]
        and not (equipement["utilisateur_id"] is None and equipement["site_id"] == utilisateur["site_id"])
    ):
        raise HTTPException(404, "Équipement inconnu ou non attribué à votre compte.")
    return equipement


@router.get("/equipements")
def lister_equipements(type: TypeEquipement | None = None, etat: Etat | None = None,
                       site_id: int | None = None, recherche: str | None = None,
                       cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Équipements de la personne, puis équipements partagés ; tout le parc pour le support."""
    conditions, valeurs = ["1 = 1"], []
    if utilisateur["role"] == "utilisateur":
        conditions.append("(e.utilisateur_id = ? OR (e.utilisateur_id IS NULL AND e.site_id = ?))")
        valeurs += [utilisateur["id"], utilisateur["site_id"]]
    for colonne, valeur in (("type", type), ("etat", etat), ("site_id", site_id)):
        if valeur is not None:
            conditions.append(f"e.{colonne} = ?")
            valeurs.append(valeur)
    if recherche:
        conditions.append("instr(lower(e.code || ' ' || e.modele || ' ' || COALESCE(e.emplacement, '')), lower(?))")
        valeurs.append(recherche)
    return lister(cx, f"{EQUIPEMENTS} WHERE {' AND '.join(conditions)} ORDER BY e.utilisateur_id IS NULL, e.code", valeurs)


@router.get("/equipements/{code}")
def consulter_equipement(code: str, cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Fiche d'un équipement, avec ses logiciels."""
    equipement = equipement_visible(cx, code, utilisateur)
    equipement["logiciels"] = lister(cx, """
        SELECT l.nom, l.version FROM logiciels l
        JOIN equipement_logiciels el ON el.logiciel_id = l.id
        WHERE el.equipement_id = ? ORDER BY l.nom""", (equipement["id"],))
    return equipement


@router.post("/equipements", status_code=201)
def ajouter_equipement(corps: NouvelEquipement, cx=Depends(base), admin=Depends(exiger_role("administrateur"))):
    champs = corps.model_dump()
    with cx:
        cx.execute(f"INSERT INTO equipements ({', '.join(champs)}) VALUES ({', '.join('?' * len(champs))})",
                   tuple(champs.values()))
    return equipement_visible(cx, corps.code, admin)


@router.patch("/equipements/{code}")
def modifier_equipement(code: str, corps: ModificationEquipement, cx=Depends(base),
                        admin=Depends(exiger_role("administrateur"))):
    """Ne modifie que les champs envoyés. utilisateur_id à null rend l'équipement partagé."""
    equipement = equipement_visible(cx, code, admin)
    with cx:
        modifier(cx, "equipements", equipement["id"], corps.model_dump(exclude_unset=True))
    return equipement_visible(cx, code, admin)


# ---------- Services ----------

@router.get("/services")
def etat_des_services(site_id: int | None = None, cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """État des services sur un site (par défaut, celui de la personne connectée)."""
    return lister(cx, """
        SELECT v.service_id AS id, v.service AS nom, s.criticite, v.site_id, v.site, v.etat
        FROM etat_services v JOIN services s ON s.id = v.service_id
        WHERE v.site_id = ? ORDER BY v.service""", (site_id or utilisateur["site_id"],))


@router.post("/services", status_code=201)
def ajouter_service(corps: NouveauService, cx=Depends(base), _=Depends(exiger_role("administrateur"))):
    with cx:
        identifiant = cx.execute("INSERT INTO services (nom, criticite) VALUES (?, ?)",
                                 (corps.nom, corps.criticite)).lastrowid
    return lire(cx, "SELECT id, nom, criticite FROM services WHERE id = ?", (identifiant,))


@router.patch("/services/{service_id}")
def modifier_service(service_id: int, corps: ModificationService, cx=Depends(base),
                     _=Depends(exiger_role("administrateur"))):
    """Une nouvelle criticité s'applique aux prochains tickets, pas aux tickets existants."""
    with cx:
        modifier(cx, "services", service_id, corps.model_dump(exclude_unset=True))
    service = lire(cx, "SELECT id, nom, criticite FROM services WHERE id = ?", (service_id,))
    if service is None:
        raise HTTPException(404, "Service inconnu.")
    return service


# ---------- Incidents ----------

@router.get("/incidents")
def lister_incidents(service_id: int | None = None, site_id: int | None = None,
                     statut: Literal["en_cours", "resolu"] | None = None,
                     du: date | None = None, au: date | None = None,
                     cx=Depends(base), _=Depends(utilisateur_courant)):
    """Incidents par service, site ou période. La période retient toute panne qui la chevauche."""
    conditions, valeurs = ["1 = 1"], []
    for condition, valeur in (
        ("i.service_id = ?", service_id),
        ("(i.site_id IS NULL OR i.site_id = ?)", site_id),
        ("i.statut = ?", statut),
        ("(i.date_fin IS NULL OR date(i.date_fin) >= ?)", du and du.isoformat()),
        ("date(i.date_debut) <= ?", au and au.isoformat()),
    ):
        if valeur is not None:
            conditions.append(condition)
            valeurs.append(valeur)
    return lister(cx, f"{INCIDENTS} WHERE {' AND '.join(conditions)} ORDER BY i.date_debut DESC", valeurs)


@router.post("/incidents", status_code=201)
def declarer_incident(corps: NouvelIncident, cx=Depends(base),
                      _=Depends(exiger_role("technicien", "administrateur"))):
    with cx:
        identifiant = cx.execute(
            "INSERT INTO incidents (titre, description, service_id, site_id, gravite, date_debut) "
            "VALUES (?, ?, ?, ?, ?, datetime('now'))",
            (corps.titre, corps.description, corps.service_id, corps.site_id, corps.gravite)).lastrowid
    return lire(cx, INCIDENTS + " WHERE i.id = ?", (identifiant,))


@router.post("/incidents/{numero}/resolution")
def resoudre_incident(numero: str, cx=Depends(base), _=Depends(exiger_role("technicien", "administrateur"))):
    numero = numero.strip().upper()
    incident = lire(cx, INCIDENTS + " WHERE i.numero = ?", (numero,))
    if incident is None:
        raise HTTPException(404, "Incident introuvable.")
    if incident["statut"] == "resolu":
        raise HTTPException(409, "Cet incident est déjà résolu.")
    with cx:
        cx.execute("UPDATE incidents SET statut = 'resolu', date_fin = datetime('now') WHERE id = ?", (incident["id"],))
    return lire(cx, INCIDENTS + " WHERE i.id = ?", (incident["id"],))
