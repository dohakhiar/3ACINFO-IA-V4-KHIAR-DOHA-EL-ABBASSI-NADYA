"""Essai du modèle et des trois prompts, sans agent.

    python -m ai.essai_modele
"""

from ai.brouillon import BrouillonTicket
from ai.modele import creer_modele
from ai.prompts import DIAGNOSTIC, PROCEDURE, SYNTHESE

IMANE = {"prenom": "Imane", "role": "utilisateur", "equipement": "PC-001", "systeme": "Windows 11"}
DOCUMENTATION = """[S1] Étape 1
Vérifier que la connexion Internet fonctionne en ouvrant un site web.

[S1] Étape 2
Fermer le client VPN, le rouvrir, puis saisir de nouveau ses identifiants."""


def main():
    modele = creer_modele()

    print("===== 1. DIAGNOSTIC =====")
    messages = [("human", "Mon VPN ne marche plus et j'ai une réunion dans une heure.")]
    reponse = (DIAGNOSTIC | modele).invoke({**IMANE, "messages": messages})
    print(reponse.text)

    print("\n===== 2. PROCÉDURE =====")
    messages += [
        ("ai", "Quel message d'erreur vois-tu ?"),
        ("human", "Erreur d'authentification. Internet fonctionne, j'ai déjà ouvert un site web."),
    ]
    reponse = (PROCEDURE | modele).invoke({**IMANE, "messages": messages, "contexte": DOCUMENTATION})
    print(reponse.text)

    print("\n===== 3. SYNTHÈSE =====")
    messages += [
        ("ai", "Ferme le client VPN, rouvre-le, puis saisis de nouveau tes identifiants [S1]."),
        ("human", "C'est fait, mais ça ne marche toujours pas."),
    ]
    brouillon = (SYNTHESE | modele.with_structured_output(BrouillonTicket)).invoke({**IMANE, "messages": messages})
    print(brouillon.model_dump_json(indent=2))


if __name__ == "__main__":
    main()