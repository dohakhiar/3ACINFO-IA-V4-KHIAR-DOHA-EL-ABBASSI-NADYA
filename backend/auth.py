"""Utilisateur connecté.

VERSION PROVISOIRE : tout le monde est connecté en tant qu'Imane. Nadya remplace
le contenu de utilisateur_courant() par la vraie authentification, sans changer
le format du résultat (voir docs/contrats.md).
"""


def utilisateur_courant():
    return {"id": 1, "prenom": "Imane", "nom": "Tazi", "role": "utilisateur", "site_id": 1}
