"""Crée la base ResolvIT et y insère le jeu de démonstration.

    python data/init_db.py            crée la base (refuse d'écraser une base existante)
    python data/init_db.py --reset    supprime la base et la recrée

Aucune dépendance à installer. Toutes les données sont fictives. Les dates sont
calculées par rapport au moment de l'exécution : relancer avec --reset avant une
démonstration remet, par exemple, la clôture de INC-1042 à la veille.
"""

import argparse
import hashlib
import hmac
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SCHEMA = Path(__file__).resolve().parent / "schema.sql"
MOT_DE_PASSE_DEMO = "Demo2026!"
PREMIER_TICKET = 1021
PREMIER_INCIDENT = 201


# ---------- Mots de passe ----------

def hacher(mot_de_passe):
    sel = os.urandom(16)
    empreinte = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1)
    return f"scrypt${sel.hex()}${empreinte.hex()}"


def verifier(mot_de_passe, valeur):
    """À réutiliser dans le backend pour la connexion."""
    _, sel, attendu = valeur.split("$")
    empreinte = hashlib.scrypt(mot_de_passe.encode(), salt=bytes.fromhex(sel), n=2**14, r=8, p=1)
    return hmac.compare_digest(empreinte.hex(), attendu)


# ---------- Données de référence ----------

SITES = ["Casablanca", "Rabat", "Tanger"]

SERVICES = [  # nom, criticité (3 = très critique)
    ("Wi-Fi", 2), ("VPN", 3), ("Messagerie", 3), ("Impression", 1),
    ("Comptes et accès", 3), ("Partage de fichiers", 2),
    ("Téléphonie", 1), ("Postes de travail", 2),
]

CATEGORIES = ["Réseau", "VPN", "Messagerie", "Impression", "Compte", "Logiciel", "Matériel", "Sécurité"]

PRIORITES = [("P1", "Critique", 4), ("P2", "Élevée", 8), ("P3", "Moyenne", 24), ("P4", "Faible", 72)]

STATUTS = [("ouvert", "Ouvert"), ("en_cours", "En cours"), ("resolu", "Résolu"),
           ("cloture", "Clôturé"), ("rouvert", "Rouvert")]

TRANSITIONS = [
    ("ouvert", "en_cours"), ("ouvert", "resolu"), ("ouvert", "cloture"),
    ("en_cours", "resolu"), ("en_cours", "cloture"),
    ("resolu", "cloture"), ("resolu", "rouvert"),
    ("cloture", "rouvert"),
    ("rouvert", "en_cours"), ("rouvert", "resolu"), ("rouvert", "cloture"),
]

PARAMETRES = [
    ("delai_reouverture_jours", "7", "Délai après la clôture pendant lequel un ticket peut être rouvert"),
]


def priorite(impact, urgence, criticite):
    total = impact + urgence + criticite
    return "P1" if total >= 8 else "P2" if total >= 6 else "P3" if total >= 4 else "P4"


# ---------- Utilisateurs et parc ----------

UTILISATEURS = [  # prénom, nom, rôle, site
    ("Imane", "Tazi", "utilisateur", "Casablanca"),
    ("Reda", "Alaoui", "utilisateur", "Casablanca"),
    ("Lina", "Berrada", "utilisateur", "Rabat"),
    ("Youssef", "Naciri", "utilisateur", "Casablanca"),
    ("Salma", "Idrissi", "utilisateur", "Rabat"),
    ("Karim", "Fassi", "utilisateur", "Tanger"),
    ("Hajar", "Benkirane", "utilisateur", "Casablanca"),
    ("Omar", "Chraibi", "utilisateur", "Rabat"),
    ("Sara", "Lamrani", "utilisateur", "Tanger"),
    ("Mehdi", "Ouazzani", "utilisateur", "Casablanca"),
    ("Nora", "Sefrioui", "utilisateur", "Tanger"),
    ("Anas", "Kettani", "utilisateur", "Rabat"),
    ("Hamza", "Rami", "technicien", "Casablanca"),
    ("Leila", "Mansouri", "technicien", "Rabat"),
    ("Adil", "Bennis", "technicien", "Tanger"),
    ("Samir", "Zerouali", "administrateur", "Casablanca"),
]

W, M, U = "Windows 11", "macOS", "Ubuntu 24.04"
EQUIPEMENTS = [  # code, type, modèle, système, emplacement, état, site, propriétaire
    ("PC-001", "ordinateur", "Portable Atlas 14", W, "Télétravail", "en_service", "Casablanca", "Imane"),
    ("PC-002", "ordinateur", "Portable Atlas 14", W, "3e étage", "en_service", "Casablanca", "Reda"),
    ("PC-003", "ordinateur", "Portable Atlas 15", W, "1er étage", "en_service", "Rabat", "Lina"),
    ("PC-004", "ordinateur", "Portable Rif Pro", M, "2e étage", "en_service", "Casablanca", "Youssef"),
    ("PC-005", "ordinateur", "Portable Atlas 14", W, "2e étage", "en_service", "Rabat", "Salma"),
    ("PC-006", "ordinateur", "Portable Atlas 15", U, "1er étage", "en_service", "Tanger", "Karim"),
    ("PC-007", "ordinateur", "Fixe Toubkal", W, "2e étage", "en_service", "Casablanca", "Hajar"),
    ("PC-008", "ordinateur", "Portable Rif Pro", M, "1er étage", "en_service", "Rabat", "Omar"),
    ("PC-009", "ordinateur", "Fixe Toubkal", W, "Accueil", "en_panne", "Tanger", "Sara"),
    ("PC-010", "ordinateur", "Portable Atlas 14", W, "2e étage", "en_service", "Casablanca", "Mehdi"),
    ("PC-011", "ordinateur", "Portable Atlas 14", W, "1er étage", "en_service", "Tanger", "Nora"),
    ("PC-012", "ordinateur", "Portable Atlas 15", U, "2e étage", "en_service", "Rabat", "Anas"),
    ("PC-013", "ordinateur", "Portable Atlas 15", W, "Support", "en_service", "Casablanca", "Hamza"),
    ("PC-014", "ordinateur", "Portable Atlas 15", U, "Support", "en_service", "Rabat", "Leila"),
    ("PC-015", "ordinateur", "Portable Atlas 15", W, "Support", "en_service", "Tanger", "Adil"),
    ("PC-016", "ordinateur", "Portable Rif Pro", M, "Support", "en_service", "Casablanca", "Samir"),
    ("TEL-001", "telephone", "Smartphone Argan 5", "Android", "Mobile", "en_service", "Casablanca", "Imane"),
    ("TEL-002", "telephone", "Smartphone Argan 5", "Android", "Mobile", "en_service", "Rabat", "Lina"),
    ("TEL-003", "telephone", "Smartphone Argan 5", "Android", "Mobile", "en_service", "Tanger", "Karim"),
    ("TEL-004", "telephone", "Smartphone Argan 5", "Android", "Mobile", "en_service", "Casablanca", "Hajar"),
    ("IMP-001", "imprimante", "Imprimante Zellige 200", None, "1er étage", "en_service", "Casablanca", None),
    ("IMP-002", "imprimante", "Imprimante Zellige 400", None, "2e étage", "en_panne", "Casablanca", None),
    ("IMP-003", "imprimante", "Imprimante Zellige 200", None, "1er étage", "en_service", "Rabat", None),
    ("IMP-004", "imprimante", "Imprimante Zellige 200", None, "2e étage", "en_maintenance", "Rabat", None),
    ("IMP-005", "imprimante", "Imprimante Zellige 400", None, "Accueil", "en_service", "Tanger", None),
    ("WIFI-001", "borne_wifi", "Borne Sahara 6", None, "2e étage", "en_service", "Casablanca", None),
    ("WIFI-002", "borne_wifi", "Borne Sahara 6", None, "3e étage", "en_service", "Casablanca", None),
    ("WIFI-003", "borne_wifi", "Borne Sahara 6", None, "1er étage", "en_panne", "Rabat", None),
    ("WIFI-004", "borne_wifi", "Borne Sahara 6", None, "1er étage", "en_service", "Tanger", None),
    ("SRV-001", "serveur", "Serveur de fichiers", "Ubuntu 24.04", "Salle serveurs", "en_service", "Casablanca", None),
]

LOGICIELS = [("Client VPN Medina", "4.2"), ("Client de messagerie Riad", "11.0"),
             ("Suite bureautique Zitoun", "2026"), ("Antivirus Kasbah", "8.1")]

INCIDENTS = [  # titre, description, service, site, gravité, début (h), fin (h)
    ("Coupure de la messagerie", "Redémarrage du serveur après une mise à jour.", "Messagerie", "Tanger", "panne", 480, 474),
    ("Lenteurs du partage de fichiers", "Disque du serveur presque plein, espace libéré.", "Partage de fichiers", None, "degrade", 300, 280),
    ("Coupures Wi-Fi au 3e étage", "Borne WIFI-002 instable, micrologiciel mis à jour.", "Wi-Fi", "Casablanca", "degrade", 190, 170),
    ("Panne de messagerie", "Envoi et réception impossibles pour tout le site. Intervention en cours.", "Messagerie", "Casablanca", "panne", 3, None),
    ("Panne du Wi-Fi", "Borne WIFI-003 hors service, remplacement prévu.", "Wi-Fi", "Rabat", "panne", 5, None),
]

# ---------- Tickets ----------
# Du plus ancien au plus récent : le premier reçoit le numéro INC-1021.
# créé, résolu et clôturé : nombre d'heures avant l'exécution du script.

def t(qui, titre, description, categorie, service, equipement, impact, urgence, statut, cree,
      technicien=None, essais=None, solution=None, resolu=None, cloture=None, rouvert=None, incident=None):
    return locals()


TICKETS = [
    t("Hajar", "Imprimante introuvable", "L'imprimante du 1er étage n'apparaît plus dans la liste.", "Impression", "Impression", "IMP-001", 1, 1, "cloture", 700, "Hamza", "Redémarrage du poste", "Imprimante ajoutée de nouveau.", 690, 670),
    t("Omar", "Mot de passe expiré", "Impossible d'ouvrir une session ce matin.", "Compte", "Comptes et accès", "PC-008", 1, 3, "cloture", 650, "Leila", None, "Réinitialisation effectuée par le portail.", 648, 640),
    t("Karim", "Messagerie inaccessible", "Le client de messagerie affiche une erreur de connexion.", "Messagerie", "Messagerie", "PC-006", 2, 2, "cloture", 479, "Adil", "Redémarrage du client", "Service rétabli après l'incident du site.", 474, 460, incident=1),
    t("Nora", "Écran externe non détecté", "Le deuxième écran reste noir.", "Matériel", "Postes de travail", "PC-011", 1, 1, "cloture", 430, "Adil", "Autre câble essayé", "Pilote graphique mis à jour.", 410, 400),
    t("Salma", "Accès refusé à un dossier partagé", "Le dossier du projet Atlas refuse l'accès.", "Compte", "Partage de fichiers", "PC-005", 1, 2, "cloture", 400, "Leila", None, "Droits ajoutés après accord du responsable.", 380, 370),
    t("Mehdi", "Suite bureautique bloquée au démarrage", "La fenêtre se ferme juste après l'ouverture.", "Logiciel", "Postes de travail", "PC-010", 1, 2, "cloture", 350, "Hamza", "Redémarrage du poste", "Réparation de l'installation.", 330, 320),
    t("Anas", "Partage de fichiers très lent", "L'ouverture d'un document prend plusieurs minutes.", "Réseau", "Partage de fichiers", "PC-012", 2, 2, "cloture", 298, "Leila", None, "Espace libéré sur le serveur.", 280, 270, incident=2),
    t("Youssef", "VPN refusé après changement de mot de passe", "Erreur d'authentification à la connexion.", "VPN", "VPN", "PC-004", 1, 2, "resolu", 260, "Hamza", "Nouvelle saisie des identifiants", "Ancien mot de passe supprimé du trousseau.", 250),
    t("Sara", "Poste qui ne démarre plus", "Écran noir après la mise sous tension.", "Matériel", "Postes de travail", "PC-009", 1, 3, "en_cours", 240, "Adil", "Changement de prise électrique"),
    t("Lina", "Demande d'installation d'un logiciel", "Besoin de la suite bureautique sur mon poste.", "Logiciel", "Postes de travail", "PC-003", 1, 1, "resolu", 230, "Leila", None, "Logiciel autorisé installé.", 200),
    t("Karim", "Téléphone non synchronisé", "Le calendrier n'est plus à jour sur le téléphone.", "Messagerie", "Messagerie", "TEL-003", 1, 1, "resolu", 220, "Adil", "Redémarrage du téléphone", "Compte ajouté de nouveau.", 200),
    t("Omar", "Bourrage papier répété", "L'imprimante du 2e étage se bloque à chaque impression.", "Impression", "Impression", "IMP-004", 2, 1, "en_cours", 215, "Leila", "Bac vidé et refermé"),
    t("Hajar", "Appels sans son", "Mon correspondant ne m'entend pas.", "Matériel", "Téléphonie", "TEL-004", 1, 2, "rouvert", 210, "Hamza", "Redémarrage du téléphone", "Réglage du micro corrigé.", 190, 180, 60),
    t("Nora", "Courriels indésirables nombreux", "Je reçois une dizaine de messages publicitaires par jour.", "Messagerie", "Messagerie", "PC-011", 1, 1, "resolu", 205, "Adil", None, "Filtre renforcé.", 185),
    t("Salma", "Ordinateur très lent", "Le poste met dix minutes à démarrer.", "Matériel", "Postes de travail", "PC-005", 1, 2, "en_cours", 202, "Leila", "Fermeture des applications inutiles"),
    t("Anas", "Courriel suspect reçu", "Un message demande de confirmer mon compte. Je n'ai pas cliqué.", "Sécurité", "Messagerie", "PC-012", 1, 2, "cloture", 200, "Leila", None, "Message supprimé, expéditeur bloqué.", 198, 196),
    t("Youssef", "Wi-Fi faible en salle de réunion", "Le signal disparaît par moments au 2e étage.", "Réseau", "Wi-Fi", "WIFI-001", 2, 1, "rouvert", 196, "Hamza", None, "Canal de la borne modifié.", 150, 140, 30),
    t("Reda", "Double écran mal configuré", "L'image est dupliquée au lieu d'être étendue.", "Matériel", "Postes de travail", "PC-002", 1, 1, "en_cours", 194, "Hamza", "Nouveau branchement"),
    t("Sara", "Compte verrouillé", "Compte verrouillé après plusieurs essais.", "Compte", "Comptes et accès", None, 1, 2, "ouvert", 193),
    t("Mehdi", "Antivirus non à jour", "Une alerte indique une base de signatures ancienne.", "Sécurité", "Postes de travail", "PC-010", 1, 2, "en_cours", 192, "Hamza"),
    t("Lina", "Impression en noir et blanc uniquement", "La couleur ne sort plus au 1er étage.", "Impression", "Impression", "IMP-003", 1, 1, "ouvert", 191),
    t("Reda", "Wi-Fi qui coupe", "La connexion se coupe toutes les dix minutes au 3e étage.", "Réseau", "Wi-Fi", "PC-002", 1, 3, "cloture", 189, "Hamza", "Oubli du réseau puis reconnexion", "Micrologiciel de la borne WIFI-002 mis à jour.", 170, 24, incident=3),
    t("Imane", "Renouvellement du casque audio", "Le casque grésille pendant les réunions.", "Matériel", "Postes de travail", "PC-001", 1, 1, "ouvert", 50),
    t("Omar", "Pas de Wi-Fi au bureau", "Le réseau n'apparaît plus depuis ce matin.", "Réseau", "Wi-Fi", "PC-008", 2, 2, "ouvert", 4, incident=5),
    t("Hajar", "Messagerie bloquée", "Aucun message envoyé ni reçu depuis ce matin.", "Messagerie", "Messagerie", "PC-007", 2, 3, "en_cours", 2, "Hamza", "Redémarrage du client", incident=4),
]


# ---------- Insertion ----------

def creer_base(chemin, maintenant=None):
    maintenant = maintenant or datetime.now(timezone.utc)

    def il_y_a(heures):
        return None if heures is None else (maintenant - timedelta(hours=heures)).strftime("%Y-%m-%d %H:%M:%S")

    cx = sqlite3.connect(chemin)
    cx.execute("PRAGMA foreign_keys = ON")
    cx.executescript(SCHEMA.read_text(encoding="utf-8"))

    with cx:
        cx.executemany("INSERT INTO sites (nom) VALUES (?)", [(s,) for s in SITES])
        cx.executemany("INSERT INTO services (nom, criticite) VALUES (?, ?)", SERVICES)
        cx.executemany("INSERT INTO categories (nom) VALUES (?)", [(c,) for c in CATEGORIES])
        cx.executemany("INSERT INTO priorites VALUES (?, ?, ?)", PRIORITES)
        cx.executemany("INSERT INTO statuts VALUES (?, ?)", STATUTS)
        cx.executemany("INSERT INTO transitions_statut VALUES (?, ?)", TRANSITIONS)
        cx.executemany("INSERT INTO parametres VALUES (?, ?, ?)", PARAMETRES)
        cx.executemany("INSERT INTO matrice_priorite VALUES (?, ?, ?, ?)",
                       [(i, u, c, priorite(i, u, c)) for i in (1, 2, 3) for u in (1, 2, 3) for c in (1, 2, 3)])

        site = dict(cx.execute("SELECT nom, id FROM sites"))
        service = dict(cx.execute("SELECT nom, id FROM services"))
        categorie = dict(cx.execute("SELECT nom, id FROM categories"))
        criticite = dict(SERVICES)
        delai = {code: heures for code, _, heures in PRIORITES}

        for prenom, nom, role, lieu in UTILISATEURS:
            cx.execute("INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe_hash, role, site_id) VALUES (?, ?, ?, ?, ?, ?)",
                       (nom, prenom, f"{prenom}.{nom}@resolvit.example".lower(), hacher(MOT_DE_PASSE_DEMO), role, site[lieu]))
        personne = dict(cx.execute("SELECT prenom, id FROM utilisateurs"))

        # 192.0.2.0/24 est une plage réservée aux exemples (RFC 5737)
        for n, (code, type_, modele, systeme, lieu, etat, ville, qui) in enumerate(EQUIPEMENTS, start=10):
            cx.execute("INSERT INTO equipements (code, type, modele, systeme, adresse_ip, emplacement, etat, site_id, utilisateur_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (code, type_, modele, systeme, f"192.0.2.{n}", lieu, etat, site[ville], personne.get(qui)))
        equipement = dict(cx.execute("SELECT code, id FROM equipements"))

        cx.executemany("INSERT INTO logiciels (nom, version) VALUES (?, ?)", LOGICIELS)
        cx.execute("INSERT INTO equipement_logiciels SELECT e.id, l.id FROM equipements e, logiciels l WHERE e.type = 'ordinateur'")

        for n, (titre, description, nom, ville, gravite, debut, fin) in enumerate(INCIDENTS):
            cx.execute("INSERT INTO incidents (id, titre, description, service_id, site_id, gravite, statut, date_debut, date_fin) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (PREMIER_INCIDENT + n, titre, description, service[nom], site.get(ville), gravite,
                        "en_cours" if fin is None else "resolu", il_y_a(debut), il_y_a(fin)))

        for numero, k in enumerate(TICKETS, start=PREMIER_TICKET):
            niveau = priorite(k["impact"], k["urgence"], criticite[k["service"]])
            encore_ferme = k["statut"] in ("resolu", "cloture")
            cx.execute(
                "INSERT INTO tickets (id, titre, description, essais_realises, categorie_id, service_id, equipement_id, incident_id, "
                "demandeur_id, technicien_id, impact, urgence, priorite, statut, date_creation, date_echeance, date_resolution, date_cloture) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (numero, k["titre"], k["description"], k["essais"], categorie[k["categorie"]], service[k["service"]],
                 equipement.get(k["equipement"]), k["incident"] and PREMIER_INCIDENT + k["incident"] - 1,
                 personne[k["qui"]], personne.get(k["technicien"]), k["impact"], k["urgence"], niveau, k["statut"],
                 il_y_a(k["cree"]), il_y_a(k["cree"] - delai[niveau]),
                 il_y_a(k["resolu"]) if encore_ferme else None,
                 il_y_a(k["cloture"]) if k["statut"] == "cloture" else None))

            demandeur, technicien = personne[k["qui"]], personne.get(k["technicien"])
            suivi = []
            if technicien:
                suivi.append((technicien, "prise_en_charge", "Ticket pris en charge.", k["cree"] - 1))
            if k["solution"]:
                suivi.append((technicien, "resolution", k["solution"], k["resolu"]))
            if k["cloture"] is not None:
                suivi.append((demandeur, "cloture", "Solution confirmée, ticket clôturé.", k["cloture"]))
            if k["rouvert"] is not None:
                suivi.append((demandeur, "reouverture", "Le problème est réapparu.", k["rouvert"]))
            cx.executemany("INSERT INTO interventions (ticket_id, auteur_id, type, contenu, date) VALUES (?, ?, ?, ?, ?)",
                           [(numero, auteur, type_, texte, il_y_a(h)) for auteur, type_, texte, h in suivi])
    return cx


def main():
    options = argparse.ArgumentParser(description="Crée la base ResolvIT avec ses données de démonstration.")
    options.add_argument("--base", type=Path, default=RACINE / "resolvit.db", help="chemin de la base")
    options.add_argument("--reset", action="store_true", help="supprime la base existante avant de la recréer")
    args = options.parse_args()

    if args.base.exists():
        if not args.reset:
            raise SystemExit(f"{args.base.name} existe déjà. Ajoutez --reset pour la supprimer et la recréer.")
        args.base.unlink()

    cx = creer_base(args.base)
    print(f"Base créée : {args.base}")
    for table in ("utilisateurs", "equipements", "services", "incidents", "tickets", "interventions"):
        print(f"  {table:<14}{cx.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]:>4}")
    cx.close()
    print(f"Mot de passe des comptes de démonstration : {MOT_DE_PASSE_DEMO}")


if __name__ == "__main__":
    main()
