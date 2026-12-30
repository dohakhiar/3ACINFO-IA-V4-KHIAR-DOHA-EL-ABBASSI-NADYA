"""Profil de l'utilisateur, utilisé pour adapter les réponses."""

from dataclasses import dataclass

from backend.base import chemin_base, lire, ouvrir


@dataclass
class Profil:
    id: int
    prenom: str
    role: str
    equipement: str
    systeme: str


def lire_profil(utilisateur_id):
    """Lit le prénom, le rôle et l'ordinateur de l'utilisateur dans la base."""
    cx = ouvrir(chemin_base())
    try:
        ligne = lire(cx, """
            SELECT u.id, u.prenom, u.role, e.code AS equipement, e.systeme
            FROM utilisateurs u
            LEFT JOIN equipements e ON e.utilisateur_id = u.id AND e.type = 'ordinateur'
            WHERE u.id = ? AND u.actif = 1""", (utilisateur_id,))
    finally:
        cx.close()
    if ligne is None:
        raise ValueError(f"Utilisateur {utilisateur_id} inconnu.")
    return Profil(ligne["id"], ligne["prenom"], ligne["role"],
                  ligne["equipement"] or "inconnu", ligne["systeme"] or "inconnu")