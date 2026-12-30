"""Routes de l'assistant (Doha) : conversations, messages, confirmations."""

import asyncio
import json
import logging
import re
from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel, StringConstraints

from ai.agent import creer_agent
from ai.profil import lire_profil
from backend.auth import base, utilisateur_courant
from backend.base import lire, lister
from backend.tickets import calculer_priorite

journal = logging.getLogger("resolvit")
router = APIRouter(prefix="/api/chat", tags=["Assistant"])

memoire = InMemorySaver()                 # contexte de l'agent, une entrée par conversation
en_attente = {}                           # conversation -> action que l'utilisateur doit confirmer
verrous = defaultdict(asyncio.Lock)       # une seule demande à la fois par conversation


class Question(BaseModel):
    contenu: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]
    conversation_id: int | None = None


class Decision(BaseModel):
    accepte: bool
    parametres: dict | None = None


# ---------- Routes ----------

@router.get("/conversations")
def conversations(utilisateur=Depends(utilisateur_courant), cx=Depends(base)):
    """Conversations de l'utilisateur, la plus récente en premier."""
    return lister(cx, """SELECT id, titre, date_creation FROM conversations
                         WHERE utilisateur_id = ? ORDER BY id DESC""", (utilisateur["id"],))


@router.get("/conversations/{conversation_id}")
def conversation(conversation_id: int, utilisateur=Depends(utilisateur_courant), cx=Depends(base)):
    """Messages d'une conversation, et l'action à confirmer s'il y en a une."""
    trouvee = trouver(cx, conversation_id, utilisateur)
    return {**trouvee, "messages": lire_messages(cx, conversation_id), "confirmation": a_confirmer(cx, conversation_id)}


@router.post("/messages")
async def envoyer(question: Question, utilisateur=Depends(utilisateur_courant), cx=Depends(base)):
    """Envoie une question à l'agent. Sans conversation_id, une conversation est créée."""
    nouvelle = question.conversation_id is None
    if nouvelle:
        conversation_id = await creer(cx, utilisateur, question.contenu)
    else:
        conversation_id = trouver(cx, question.conversation_id, utilisateur)["id"]

    async with verrous[conversation_id]:
        if conversation_id in en_attente:
            raise HTTPException(409, "Confirmez ou refusez d'abord l'action proposée.")
        messages = [("human", question.contenu)]
        if await memoire.aget_tuple(reglages(conversation_id)) is None:
            # Le serveur a redémarré : l'agent relit la conversation dans la base.
            anciens = lire_messages(cx, conversation_id)
            messages = [("human" if m["role"] == "utilisateur" else "ai", m["contenu"]) for m in anciens] + messages
        try:
            reponse = await interroger(utilisateur, conversation_id, {"messages": messages})
        except Exception as erreur:
            if nouvelle:
                with cx:
                    cx.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            raise traduire(erreur, "L'assistant est indisponible. Réessayez dans un instant, "
                                   "ou créez votre ticket depuis « Tickets et parc ».") from erreur
        enregistrer(cx, conversation_id, "utilisateur", {"contenu": question.contenu})
        enregistrer(cx, conversation_id, "assistant", reponse)
    return {"conversation_id": conversation_id, "reponse": reponse, "confirmation": a_confirmer(cx, conversation_id)}


@router.post("/conversations/{conversation_id}/confirmation")
async def confirmer(conversation_id: int, decision: Decision,
                    utilisateur=Depends(utilisateur_courant), cx=Depends(base)):
    """Accepte, corrige ou refuse l'action proposée par l'agent."""
    trouver(cx, conversation_id, utilisateur)
    async with verrous[conversation_id]:
        if conversation_id not in en_attente:
            raise HTTPException(409, "Aucune action à confirmer.")
        demande = en_attente.pop(conversation_id)
        try:
            reponse = await interroger(utilisateur, conversation_id, Command(resume={demande.id: decision.model_dump()}))
        except Exception as erreur:
            raise traduire(erreur, "L'assistant ne répond plus. Vérifiez vos tickets avant de recommencer.") from erreur
        enregistrer(cx, conversation_id, "assistant", reponse)
    return {"conversation_id": conversation_id, "reponse": reponse, "confirmation": a_confirmer(cx, conversation_id)}


# ---------- Agent ----------

def reglages(conversation_id):
    return {"configurable": {"thread_id": str(conversation_id)}}


async def interroger(utilisateur, conversation_id, entree):
    """Lance ou reprend l'agent. Retourne sa réponse, ou None s'il attend une confirmation."""
    try:
        profil = lire_profil(utilisateur["id"])
        agent = await creer_agent(profil, memoire)
        etat = await agent.ainvoke(entree, reglages(conversation_id), context=profil)
    except Exception:
        journal.exception("Agent indisponible")
        await memoire.adelete_thread(str(conversation_id))
        raise
    if demandes := etat.get("__interrupt__"):
        en_attente[conversation_id] = demandes[0]
        return None
    return resumer(etat["messages"])


def traduire(erreur, message):
    """Choisit un message lisible, sans détail technique."""
    if getattr(erreur, "status_code", None) == 429:
        return HTTPException(429, "L'assistant reçoit trop de demandes. Réessayez dans une minute.")
    return HTTPException(503, message)


def resultat_affiche(message):
    """Résultat d'un outil, sans les consignes destinées à l'IA."""
    if message.artifact and message.artifact["sources"]:
        return "\n".join(source["libelle"] for source in message.artifact["sources"])
    return message.text


def resumer(messages):
    """Prépare la réponse affichée : le texte, les sources citées et les outils utilisés."""
    contenu = messages[-1].text
    outils = []
    for message in reversed(messages):
        if message.type == "human":
            break
        if message.type == "tool":
            outils.insert(0, {"nom": message.name, "reussi": message.status != "error", "resultat": resultat_affiche(message)})

    documents = [m.artifact["sources"] for m in messages if m.type == "tool" and m.artifact]
    cites = {int(numero) for numero in re.findall(r"\bS(\d+)\b", contenu)}
    sources = [s for s in documents[-1] if s["numero"] in cites] if documents else []
    return {"contenu": contenu, "sources": sources, "outils": outils}


# ---------- Base ----------

def a_confirmer(cx, conversation_id):
    """Action proposée par l'agent. Pour un nouveau ticket, la base donne la priorité prévue."""
    demande = en_attente.get(conversation_id)
    if demande is None:
        return None
    champs = demande.value["parametres"]
    service = lire(cx, "SELECT id FROM services WHERE nom = ?", (champs.get("service"),))
    impact, urgence = champs.get("impact"), champs.get("urgence")
    priorite = None
    if champs.get("operation") == "creer" and service and impact in (1, 2, 3) and urgence in (1, 2, 3):
        priorite = calculer_priorite(cx, service["id"], impact, urgence)
    return {**demande.value, "priorite": priorite}


def trouver(cx, conversation_id, utilisateur):
    """Une conversation n'est visible que par son propriétaire."""
    trouvee = lire(cx, "SELECT id, titre, date_creation FROM conversations WHERE id = ? AND utilisateur_id = ?",
                   (conversation_id, utilisateur["id"]))
    if trouvee is None:
        raise HTTPException(404, "Conversation introuvable.")
    return trouvee


async def creer(cx, utilisateur, contenu):
    titre = contenu if len(contenu) <= 60 else contenu[:59] + "…"
    with cx:
        identifiant = cx.execute("INSERT INTO conversations (utilisateur_id, titre) VALUES (?, ?)",
                                 (utilisateur["id"], titre)).lastrowid
    # Après init_db --reset, les numéros recommencent à 1 : on efface l'ancien contexte.
    en_attente.pop(identifiant, None)
    await memoire.adelete_thread(str(identifiant))
    return identifiant


def lire_messages(cx, conversation_id):
    messages = lister(cx, """SELECT id, role, contenu, sources, outils, date FROM messages
                             WHERE conversation_id = ? ORDER BY id""", (conversation_id,))
    for message in messages:
        for champ in ("sources", "outils"):
            message[champ] = json.loads(message[champ] or "[]")
    return messages


def enregistrer(cx, conversation_id, role, message):
    """Garde un message. Rien à garder si l'agent attend une confirmation."""
    if message is None:
        return
    with cx:
        cx.execute("INSERT INTO messages (conversation_id, role, contenu, sources, outils) VALUES (?, ?, ?, ?, ?)",
                   (conversation_id, role, message["contenu"],
                    json.dumps(message.get("sources", []), ensure_ascii=False),
                    json.dumps(message.get("outils", []), ensure_ascii=False)))
