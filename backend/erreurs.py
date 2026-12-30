"""Gestion centralisée des erreurs : toujours {"detail": "phrase lisible"}."""

import logging
import sqlite3

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

journal = logging.getLogger("resolvit")

# Messages levés par les règles de gestion de data/schema.sql
REGLES_DE_GESTION = (
    "Transition de statut non autorisée",
    "Équipement non attribué au demandeur",
    "Délai de réouverture dépassé",
)

# Autres contraintes de la base : début du message SQLite, code HTTP, phrase
CONTRAINTES = (
    ("UNIQUE", 409, "Cet élément existe déjà."),
    ("FOREIGN KEY", 422, "Un élément indiqué (site, service, catégorie, utilisateur...) n'existe pas."),
    ("NOT NULL", 422, "Une valeur obligatoire est vide."),
    ("CHECK", 422, "Une valeur n'est pas autorisée."),
)

# Erreurs de saisie les plus courantes, traduites
VALIDATION = {
    "missing": "valeur obligatoire",
    "string_too_short": "texte trop court",
    "string_too_long": "texte trop long",
    "int_parsing": "nombre entier attendu",
    "int_type": "nombre entier attendu",
    "greater_than_equal": "valeur trop petite",
    "less_than_equal": "valeur trop grande",
    "literal_error": "valeur non autorisée",
    "extra_forbidden": "champ inconnu",
}


def reponse(statut, detail):
    return JSONResponse({"detail": detail}, status_code=statut)


def erreur_validation(_requete, erreur):
    messages = []
    for e in erreur.errors():
        champ = str(e["loc"][-1]) if e["loc"] else "requête"
        messages.append(f"{champ} : {VALIDATION.get(e['type'], 'valeur invalide')}")
    return reponse(422, "Saisie invalide. " + " ; ".join(messages) + ".")


def erreur_integrite(_requete, erreur):
    message = str(erreur)
    if message in REGLES_DE_GESTION:
        return reponse(409, message + ".")
    for debut, statut, detail in CONTRAINTES:
        if message.startswith(debut):
            return reponse(statut, detail)
    journal.error("Contrainte non prévue : %s", message)
    return reponse(409, "La base refuse cette modification.")


def erreur_base(_requete, erreur):
    journal.error("Base indisponible : %s", erreur)
    return reponse(503, "La base de données est indisponible. Lancez python data/init_db.py.")


def erreur_imprevue(_requete, erreur):
    journal.error("Erreur imprévue", exc_info=erreur)
    return reponse(500, "Le serveur a rencontré un problème.")


def installer(app):
    app.add_exception_handler(RequestValidationError, erreur_validation)
    app.add_exception_handler(sqlite3.IntegrityError, erreur_integrite)
    app.add_exception_handler(sqlite3.OperationalError, erreur_base)
    app.add_exception_handler(Exception, erreur_imprevue)
