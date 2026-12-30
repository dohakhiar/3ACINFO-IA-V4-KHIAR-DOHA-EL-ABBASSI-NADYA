"""Réglages du serveur MCP, lus dans le fichier .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")

BASE = RACINE / (os.getenv("DATABASE_URL") or "sqlite:///./resolvit.db").removeprefix("sqlite:///")
URL = os.getenv("MCP_SERVER_URL") or "http://127.0.0.1:8001/mcp"
CLE = os.getenv("MCP_CLE") or ""