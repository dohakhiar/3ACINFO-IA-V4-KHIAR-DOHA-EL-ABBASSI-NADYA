"""L'agent ResolvIT : il choisit ses outils et garde le contexte de la conversation."""

from langchain.agents import create_agent
from langchain.agents.middleware import dynamic_prompt

from ai.modele import creer_modele
from ai.outils import outil_documentation, outils_mcp
from ai.profil import Profil
from ai.prompts import DIAGNOSTIC, PROCEDURE

CONSIGNES_OUTILS = """

Comment utiliser tes outils :
- Panne ou service qui ne marche pas : cherche d'abord si un incident est déjà déclaré avec rechercher_actifs_incidents,
  objet « service ». Dans mots, mets seulement le nom du service, sans autre mot : Wi-Fi, VPN, Messagerie, Impression,
  Comptes et accès, Partage de fichiers, Téléphonie ou Postes de travail.
  Si c'est le cas, informe l'utilisateur et ne propose pas de dépannage inutile.
- Dépannage, configuration ou règle : utilise rechercher_documentation. Cherche de nouveau si le sujet change.
- Question sur un ticket : utilise consulter_tickets.
- Priorité ou délai : utilise evaluer_priorite, ne les devine jamais.
- Si un outil refuse ou échoue, explique pourquoi avec des mots simples."""


def derniere_documentation(messages):
    """Retourne le texte trouvé par la dernière recherche, ou None s'il n'y en a pas eu."""
    for message in reversed(messages):
        if message.type == "tool" and message.name == "rechercher_documentation" and message.artifact:
            return message.artifact["contexte"] or "Aucun document trouvé."
    return None


@dynamic_prompt
def choisir_prompt(requete):
    """Diagnostic au début, puis procédure dès qu'une documentation a été cherchée."""
    contexte = derniere_documentation(requete.messages)
    prompt = DIAGNOSTIC if contexte is None else PROCEDURE
    profil = requete.runtime.context
    systeme = prompt.invoke({
        "prenom": profil.prenom, "role": profil.role, "equipement": profil.equipement,
        "systeme": profil.systeme, "contexte": contexte, "messages": [],
    }).messages[0].content
    return systeme + CONSIGNES_OUTILS


async def creer_agent(profil, memoire):
    """Assemble le modèle, les outils, les prompts et la mémoire."""
    outils = [outil_documentation(profil), *await outils_mcp(profil.id)]
    # L'écriture arrive à l'étape 7, avec la confirmation de l'utilisateur.
    outils = [outil for outil in outils if outil.name != "enregistrer_ticket"]
    return create_agent(
        creer_modele(),
        outils,
        middleware=[choisir_prompt],
        context_schema=Profil,
        checkpointer=memoire,
    )