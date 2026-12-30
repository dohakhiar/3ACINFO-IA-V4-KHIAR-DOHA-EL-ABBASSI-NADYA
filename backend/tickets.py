"""Tickets : création, suivi, affectation, interventions et statistiques.

Droits : un utilisateur ne voit que ses tickets (celui d'un autre répond 404, comme
s'il n'existait pas). Un technicien voit toute la file mais n'agit que sur les
tickets qui lui sont affectés. Un administrateur agit sur tous.
"""

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, StringConstraints

from backend.auth import base, exiger_role, utilisateur_courant
from backend.base import lire, lister, modifier
from backend.parc import equipement_visible

router = APIRouter(prefix="/api", tags=["Tickets"])

Texte = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
Titre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=150)]
Niveau = Literal[1, 2, 3]
Statut = Literal["ouvert", "en_cours", "resolu", "cloture", "rouvert"]
Priorite = Literal["P1", "P2", "P3", "P4"]

LECTURE = """
SELECT t.id, t.numero, t.titre, t.description, t.essais_realises, t.statut, t.priorite,
       p.libelle AS priorite_libelle, t.impact, t.urgence,
       t.categorie_id, c.nom AS categorie, t.service_id, s.nom AS service,
       e.code AS equipement, i.numero AS incident,
       t.demandeur_id, d.prenom || ' ' || d.nom AS demandeur, si.nom AS site,
       t.technicien_id, k.prenom || ' ' || k.nom AS technicien,
       t.date_creation, t.date_echeance, t.date_resolution, t.date_cloture,
       t.statut NOT IN ('resolu', 'cloture') AND t.date_echeance < datetime('now') AS en_retard
FROM tickets t
JOIN priorites p ON p.code = t.priorite
JOIN categories c ON c.id = t.categorie_id
JOIN services s ON s.id = t.service_id
JOIN utilisateurs d ON d.id = t.demandeur_id
JOIN sites si ON si.id = d.site_id
LEFT JOIN utilisateurs k ON k.id = t.technicien_id
LEFT JOIN equipements e ON e.id = t.equipement_id
LEFT JOIN incidents i ON i.id = t.incident_id
"""

# Type d'intervention et texte par défaut pour chaque nouveau statut
SUIVI_STATUT = {
    "en_cours": ("prise_en_charge", "Ticket pris en charge."),
    "resolu": ("resolution", None),
    "cloture": ("cloture", "Ticket clôturé."),
    "rouvert": ("reouverture", "Ticket rouvert."),
}


class NouveauTicket(BaseModel):
    titre: Titre
    description: Texte
    essais_realises: Texte | None = None
    categorie_id: int
    service_id: int
    equipement: str | None = None       # code, par exemple PC-001
    incident: str | None = None         # numéro de la panne à rattacher, par exemple PAN-204
    ignorer_incident: bool = False      # créer le ticket malgré une panne déjà déclarée
    impact: Niveau
    urgence: Niveau


class Contenu(BaseModel):
    contenu: Texte


class Affectation(BaseModel):
    technicien_id: int


class ChangementStatut(BaseModel):
    statut: Literal["en_cours", "resolu", "cloture", "rouvert"]
    commentaire: Texte | None = None


class Evaluation(BaseModel):
    impact: Niveau
    urgence: Niveau


# ---------- Outils ----------

def calculer_priorite(cx, service_id, impact, urgence):
    """Lit la priorité et le délai dans la matrice de la base (docs/contrats.md)."""
    resultat = lire(cx, """
        SELECT p.code AS priorite, p.libelle, p.delai_heures
        FROM services s
        JOIN matrice_priorite m ON m.criticite = s.criticite
        JOIN priorites p ON p.code = m.priorite
        WHERE s.id = ? AND m.impact = ? AND m.urgence = ?""", (service_id, impact, urgence))
    if resultat is None:
        raise HTTPException(404, "Service inconnu.")
    return resultat


def ticket_visible(cx, numero, utilisateur):
    ticket = lire(cx, LECTURE + " WHERE t.numero = ?", (numero.strip().upper(),))
    if ticket is None or (utilisateur["role"] == "utilisateur" and ticket["demandeur_id"] != utilisateur["id"]):
        raise HTTPException(404, "Ticket introuvable.")
    ticket["en_retard"] = bool(ticket["en_retard"])
    return ticket


def est_traitant(ticket, utilisateur):
    return utilisateur["role"] == "administrateur" or (
        utilisateur["role"] == "technicien" and ticket["technicien_id"] == utilisateur["id"])


def exiger_traitant(ticket, utilisateur):
    if not est_traitant(ticket, utilisateur):
        raise HTTPException(403, "Ce ticket ne vous est pas affecté.")


def refuser_si_cloture(ticket):
    if ticket["statut"] == "cloture":
        raise HTTPException(409, "Ce ticket est clôturé. Rouvrez-le pour le modifier.")


def consigner(cx, ticket, utilisateur, type_, contenu):
    cx.execute("INSERT INTO interventions (ticket_id, auteur_id, type, contenu) VALUES (?, ?, ?, ?)",
               (ticket["id"], utilisateur["id"], type_, contenu))


def fiche(cx, numero, utilisateur):
    """Ticket complet, avec le fil des interventions."""
    ticket = ticket_visible(cx, numero, utilisateur)
    ticket["interventions"] = lister(cx, """
        SELECT i.id, i.type, i.contenu, i.date, u.prenom || ' ' || u.nom AS auteur, u.role AS auteur_role
        FROM interventions i JOIN utilisateurs u ON u.id = i.auteur_id
        WHERE i.ticket_id = ? ORDER BY i.date, i.id""", (ticket["id"],))
    return ticket


def trouver_incident(cx, corps, utilisateur):
    """Rattache la panne indiquée, ou signale celle qui existe déjà pour éviter un doublon."""
    en_cours = lister(cx, """
        SELECT id, numero, titre FROM incidents
        WHERE statut = 'en_cours' AND service_id = ? AND (site_id IS NULL OR site_id = ?)
        ORDER BY date_debut DESC""", (corps.service_id, utilisateur["site_id"]))
    if corps.incident:
        for incident in en_cours:
            if incident["numero"] == corps.incident.strip().upper():
                return incident["id"]
        raise HTTPException(422, "Cet incident n'est pas en cours pour ce service et votre site.")
    if en_cours and not corps.ignorer_incident:
        raise HTTPException(409, f"Une panne est déjà déclarée : {en_cours[0]['numero']}, {en_cours[0]['titre']}. "
                                 "Rattachez votre ticket à cet incident ou confirmez qu'il s'agit d'un autre problème.")
    return None


# ---------- Consultation ----------

@router.get("/priorite")
def estimer_priorite(service_id: int, impact: Annotated[int, Query(ge=1, le=3)],
                     urgence: Annotated[int, Query(ge=1, le=3)],
                     cx=Depends(base), _=Depends(utilisateur_courant)):
    """Estime la priorité et le délai cible avant de créer un ticket."""
    return calculer_priorite(cx, service_id, impact, urgence)


@router.get("/tickets")
def lister_tickets(statut: Statut | None = None, priorite: Priorite | None = None,
                   categorie_id: int | None = None, service_id: int | None = None,
                   affectation: Literal["moi", "aucune"] | None = None,
                   recherche: str | None = None, du: date | None = None, au: date | None = None,
                   cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Tickets visibles, du plus prioritaire au moins prioritaire puis par échéance."""
    conditions, valeurs = ["1 = 1"], []

    def filtrer(condition, *parametres):
        conditions.append(condition)
        valeurs.extend(parametres)

    if utilisateur["role"] == "utilisateur":
        filtrer("t.demandeur_id = ?", utilisateur["id"])
    for colonne, valeur in (("statut", statut), ("priorite", priorite),
                            ("categorie_id", categorie_id), ("service_id", service_id)):
        if valeur is not None:
            filtrer(f"t.{colonne} = ?", valeur)
    if affectation == "moi":
        filtrer("t.technicien_id = ?", utilisateur["id"])
    elif affectation == "aucune":
        filtrer("t.technicien_id IS NULL")
    if recherche:
        filtrer("(instr(lower(t.titre), lower(?)) OR instr(lower(t.description), lower(?)) OR t.numero = upper(?))",
                recherche, recherche, recherche)
    if du:
        filtrer("date(t.date_creation) >= ?", du.isoformat())
    if au:
        filtrer("date(t.date_creation) <= ?", au.isoformat())
    tickets = lister(cx, f"{LECTURE} WHERE {' AND '.join(conditions)} ORDER BY t.priorite, t.date_echeance", valeurs)
    for ticket in tickets:
        ticket["en_retard"] = bool(ticket["en_retard"])
    return tickets


@router.get("/tickets/statistiques")
def statistiques(cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Volume des tickets visibles par catégorie, priorité et statut, zéros compris."""
    # demandeur vide : tous les tickets (technicien et administrateur)
    demandeur = utilisateur["id"] if utilisateur["role"] == "utilisateur" else None

    def volumes(table, cle, libelle, colonne):
        return lister(cx, f"""
            SELECT r.{cle} AS code, r.{libelle} AS libelle, COUNT(t.id) AS total
            FROM {table} r
            LEFT JOIN tickets t ON t.{colonne} = r.{cle} AND (? IS NULL OR t.demandeur_id = ?)
            GROUP BY r.{cle} ORDER BY r.rowid""", (demandeur, demandeur))

    par_statut = volumes("statuts", "code", "libelle", "statut")
    return {
        "total": sum(ligne["total"] for ligne in par_statut),
        "par_statut": par_statut,
        "par_priorite": volumes("priorites", "code", "libelle", "priorite"),
        "par_categorie": volumes("categories", "id", "nom", "categorie_id"),
    }


@router.get("/tickets/{numero}")
def consulter_ticket(numero: str, cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    return fiche(cx, numero, utilisateur)


# ---------- Actions ----------

@router.post("/tickets", status_code=201)
def creer_ticket(corps: NouveauTicket, cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Crée un ticket au nom de la personne connectée. La priorité vient de la matrice."""
    niveau = calculer_priorite(cx, corps.service_id, corps.impact, corps.urgence)
    equipement_id = equipement_visible(cx, corps.equipement, utilisateur)["id"] if corps.equipement else None
    incident_id = trouver_incident(cx, corps, utilisateur)
    with cx:
        identifiant = cx.execute("""
            INSERT INTO tickets (titre, description, essais_realises, categorie_id, service_id, equipement_id,
                                 incident_id, demandeur_id, impact, urgence, priorite, date_echeance)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now', ?))""",
            (corps.titre, corps.description, corps.essais_realises, corps.categorie_id, corps.service_id,
             equipement_id, incident_id, utilisateur["id"], corps.impact, corps.urgence, niveau["priorite"],
             f"+{niveau['delai_heures']} hours")).lastrowid
        consigner(cx, {"id": identifiant}, utilisateur, "commentaire", "Ticket créé.")
    return fiche(cx, f"INC-{identifiant}", utilisateur)


@router.post("/tickets/{numero}/commentaires", status_code=201)
def completer_ticket(numero: str, corps: Contenu, cx=Depends(base), utilisateur=Depends(utilisateur_courant)):
    """Complète un ticket : message daté du demandeur ou de la personne qui le traite."""
    ticket = ticket_visible(cx, numero, utilisateur)
    if ticket["demandeur_id"] != utilisateur["id"]:
        exiger_traitant(ticket, utilisateur)
    refuser_si_cloture(ticket)
    with cx:
        consigner(cx, ticket, utilisateur, "commentaire", corps.contenu)
    return fiche(cx, numero, utilisateur)


@router.post("/tickets/{numero}/interventions", status_code=201)
def consigner_intervention(numero: str, corps: Contenu, cx=Depends(base),
                           utilisateur=Depends(exiger_role("technicien", "administrateur"))):
    ticket = ticket_visible(cx, numero, utilisateur)
    exiger_traitant(ticket, utilisateur)
    refuser_si_cloture(ticket)
    with cx:
        consigner(cx, ticket, utilisateur, "intervention", corps.contenu)
    return fiche(cx, numero, utilisateur)


@router.post("/tickets/{numero}/prise-en-charge")
def prendre_en_charge(numero: str, cx=Depends(base), utilisateur=Depends(exiger_role("technicien"))):
    """Le technicien s'affecte un ticket libre, ou commence un ticket qui lui est affecté."""
    ticket = ticket_visible(cx, numero, utilisateur)
    with cx:
        # La condition est dans l'UPDATE : deux techniciens ne peuvent pas prendre le même ticket.
        pris = cx.execute("UPDATE tickets SET technicien_id = ?, statut = 'en_cours' "
                          "WHERE id = ? AND (technicien_id IS NULL OR technicien_id = ?) AND statut <> 'en_cours'",
                          (utilisateur["id"], ticket["id"], utilisateur["id"])).rowcount
        if not pris:
            raise HTTPException(409, "Ce ticket est déjà pris en charge ou affecté à un autre technicien.")
        consigner(cx, ticket, utilisateur, *SUIVI_STATUT["en_cours"])
    return fiche(cx, numero, utilisateur)


@router.post("/tickets/{numero}/affectation")
def affecter_ticket(numero: str, corps: Affectation, cx=Depends(base),
                    utilisateur=Depends(exiger_role("technicien", "administrateur"))):
    """Affecte ou réaffecte un ticket. Un technicien ne cède que les siens ou un ticket libre."""
    ticket = ticket_visible(cx, numero, utilisateur)
    if ticket["technicien_id"] is not None:
        exiger_traitant(ticket, utilisateur)
    refuser_si_cloture(ticket)
    technicien = lire(cx, "SELECT id, prenom, nom FROM utilisateurs "
                          "WHERE id = ? AND role = 'technicien' AND actif = 1", (corps.technicien_id,))
    if technicien is None:
        raise HTTPException(422, "Ce compte n'est pas un technicien actif.")
    if technicien["id"] == ticket["technicien_id"]:
        raise HTTPException(409, "Ce ticket est déjà affecté à ce technicien.")
    with cx:
        modifier(cx, "tickets", ticket["id"], {"technicien_id": technicien["id"]})
        consigner(cx, ticket, utilisateur, "commentaire",
                  f"Ticket affecté à {technicien['prenom']} {technicien['nom']}.")
    return fiche(cx, numero, utilisateur)


@router.post("/tickets/{numero}/statut")
def changer_statut(numero: str, corps: ChangementStatut, cx=Depends(base),
                   utilisateur=Depends(utilisateur_courant)):
    """Change le statut. La base vérifie la transition et le délai de réouverture de 7 jours.

    Le demandeur peut clôturer ou rouvrir ; seule la personne qui traite le ticket
    peut le passer en cours ou résolu. Une réouverture fixe une nouvelle
    échéance, comme le serveur MCP : maintenant + délai de la priorité.
    """
    ticket = ticket_visible(cx, numero, utilisateur)
    if not (ticket["demandeur_id"] == utilisateur["id"] and corps.statut in ("cloture", "rouvert")):
        exiger_traitant(ticket, utilisateur)
    if ticket["statut"] == corps.statut:
        raise HTTPException(409, "Ce ticket a déjà ce statut.")
    type_, texte = SUIVI_STATUT[corps.statut]
    texte = corps.commentaire or texte
    if texte is None:
        raise HTTPException(422, "Décrivez la solution dans le commentaire.")
    with cx:
        modifier(cx, "tickets", ticket["id"], {"statut": corps.statut})
        if corps.statut == "rouvert":
            niveau = calculer_priorite(cx, ticket["service_id"], ticket["impact"], ticket["urgence"])
            cx.execute("UPDATE tickets SET date_echeance = datetime('now', ?) WHERE id = ?",
                       (f"+{niveau['delai_heures']} hours", ticket["id"]))
        consigner(cx, ticket, utilisateur, type_, texte)
    return fiche(cx, numero, utilisateur)


@router.patch("/tickets/{numero}/priorite")
def reevaluer_priorite(numero: str, corps: Evaluation, cx=Depends(base),
                       utilisateur=Depends(exiger_role("technicien", "administrateur"))):
    """Change l'impact et l'urgence : la priorité et l'échéance sont relues dans la matrice.

    Le délai part de la dernière réouverture ou, à défaut, de la création.
    """
    ticket = ticket_visible(cx, numero, utilisateur)
    exiger_traitant(ticket, utilisateur)
    refuser_si_cloture(ticket)
    niveau = calculer_priorite(cx, ticket["service_id"], corps.impact, corps.urgence)
    with cx:
        cx.execute("UPDATE tickets SET impact = ?, urgence = ?, priorite = ?, "
                   "date_echeance = datetime(COALESCE((SELECT MAX(date) FROM interventions "
                   "WHERE ticket_id = tickets.id AND type = 'reouverture'), date_creation), ?) WHERE id = ?",
                   (corps.impact, corps.urgence, niveau["priorite"], f"+{niveau['delai_heures']} hours", ticket["id"]))
        consigner(cx, ticket, utilisateur, "commentaire",
                  f"Priorité réévaluée : {ticket['priorite']} vers {niveau['priorite']}.")
    return fiche(cx, numero, utilisateur)
