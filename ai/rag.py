"""Recherche dans la base de connaissances.

VERSION PROVISOIRE. Nadya remplace le contenu de rechercher() par le vrai RAG,
sans changer ses paramètres ni le format du résultat (voir docs/contrats.md).
"""

PASSAGES = [
    {"mots": ["vpn"], "texte": "Étape 1 : vérifier que la connexion Internet fonctionne en ouvrant un site web.",
     "titre": "Dépannage du VPN", "reference": "PROC-VPN", "version": "1.0", "etape": 1, "systeme": "Windows 11"},
    {"mots": ["vpn"], "texte": "Étape 2 : fermer le client VPN, le rouvrir, puis saisir de nouveau ses identifiants.",
     "titre": "Dépannage du VPN", "reference": "PROC-VPN", "version": "1.0", "etape": 2, "systeme": "Windows 11"},
    {"mots": ["rouvrir", "réouverture", "relancer"], "texte": "Un ticket clôturé peut être rouvert pendant 7 jours. Au-delà, il faut créer un nouveau ticket.",
     "titre": "Matrice de priorité et délais", "reference": "SERV-DELAIS", "version": "1.0", "etape": None, "systeme": None},
    {"mots": ["hameçonnage", "faux site", "lien suspect"], "texte": "Changer immédiatement le mot de passe depuis un autre poste, puis prévenir le support. Ne jamais communiquer son mot de passe.",
     "titre": "Conduite à tenir face à l'hameçonnage", "reference": "SEC-HAMECONNAGE", "version": "1.0", "etape": None, "systeme": None},
]


def rechercher(question, systeme=None, k=4):
    """Retourne au plus k passages, ou une liste vide si le corpus ne contient pas la réponse."""
    question = question.lower()
    trouves = [p for p in PASSAGES
               if any(mot in question for mot in p["mots"])
               and (systeme is None or p["systeme"] in (None, systeme))]
    return [{cle: valeur for cle, valeur in p.items() if cle != "mots"} for p in trouves[:k]]
