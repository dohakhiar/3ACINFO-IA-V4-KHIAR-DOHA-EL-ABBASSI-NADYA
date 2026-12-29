"""Routes de l'assistant (Doha) : conversations, messages, confirmations."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/chat", tags=["Assistant"])
