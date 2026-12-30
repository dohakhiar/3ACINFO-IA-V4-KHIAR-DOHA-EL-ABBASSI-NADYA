"""Mesure la recherche sur des questions connues : python -m ai.evaluation

Affiche, pour chaque question, la distance du meilleur passage : plus elle est
petite, plus le passage est proche. Sert à régler SEUIL_DISTANCE_COSINUS.
"""

from ai.recherche import (
    RACINE,
    SEUIL_DISTANCE_COSINUS,
    charger_collection,
    charger_encodeur,
)

# Question, système, référence du document attendu
QUESTIONS = [
    ("Comment configurer le VPN sur Windows ?", "Windows 11", "PROC-VPN-01"),
    ("Mon VPN ne se connecte plus", "macOS", "PROC-VPN-02"),
    ("Que faire si j'ai cliqué sur un lien suspect ?", "Windows 11", "PROC-SEC-01"),
    ("Je crois que j'ai donné mon mot de passe à un faux site", "Windows 11", "PROC-SEC-01"),
    ("Quelles règles un mot de passe doit-il respecter ?", "Windows 11", "POL-MDP-01"),
    ("L'imprimante ne marche pas", "Windows 11", "PROC-IMP-01"),
    ("Le Wi-Fi coupe sans arrêt", "Windows 11", "PROC-WIFI-01"),
    ("Je ne reçois plus mes courriels", "Windows 11", "PROC-MSG-01"),
    ("Impossible d'envoyer un mail à un collègue", "Windows 11", "PROC-MSG-01"),
    ("Puis-je rouvrir un ticket clôturé ?", "Windows 11", "FAQ-01"),
]

# Questions dont la réponse n'est pas dans le corpus
HORS_CORPUS = [
    "Comment réparer la carte mère de mon poste ?",
    "Comment remplacer l'écran cassé de mon ordinateur ?",
    "Quelle est la recette du couscous ?",
]


def distances(question, systeme=None):
    """Retourne les couples (distance, référence), du plus proche au plus loin."""
    collection = charger_collection(RACINE / "data" / "chroma")
    vecteur = charger_encodeur().encode([question], convert_to_numpy=True)[0].tolist()
    resultat = collection.query(
        query_embeddings=[vecteur],
        n_results=collection.count(),
        include=["metadatas", "distances"],
    )
    return [
        (distance, metadonnees["reference"])
        for distance, metadonnees in zip(resultat["distances"][0], resultat["metadatas"][0])
        if not metadonnees["obsolete"]
        and (systeme is None or metadonnees.get("systeme") in (None, systeme))
    ]


def evaluer():
    print(f"Seuil actuel : {SEUIL_DISTANCE_COSINUS}")
    print("\nDans le corpus (la distance attendue doit être sous le seuil)")
    for question, systeme, attendu in QUESTIONS:
        trouves = distances(question, systeme)
        distance = next(d for d, reference in trouves if reference == attendu)
        print(f"  {distance:.3f} {attendu:<13} | premier : {trouves[0][0]:.3f} {trouves[0][1]:<14} | {question}")
    print("\nHors corpus (la distance doit être au-dessus du seuil)")
    for question in HORS_CORPUS:
        distance, reference = distances(question)[0]
        print(f"  {distance:.3f} {reference:<13} | {question}")


if __name__ == "__main__":
    evaluer()
