"""Model selection logic based on intent and availability."""

import logging
import os

from app.clients import deepseek_client, gemini_client

logger = logging.getLogger(__name__)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")


def select_model(intent: dict, ollama_available: bool = True) -> list[dict]:
    """Select models to try based on intent and availability.

    Returns a prioritized list of model configurations:
    [
        {"provider": "ollama", "model": "llama3.2:1b", "priority": 1},
        {"provider": "deepseek", "model": "deepseek-chat", "priority": 2},
        ...
    ]
    """
    models = []

    # Priority 1: Ollama (always first for local/offline operation)
    if ollama_available:
        models.append({
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "priority": 1,
        })

    # Priority 2: DeepSeek (if configured)
    if deepseek_client.is_configured():
        models.append({
            "provider": "deepseek",
            "model": "deepseek-chat",
            "priority": 2,
        })

    # Priority 3: Gemini (if configured)
    if gemini_client.is_configured():
        models.append({
            "provider": "gemini",
            "model": "gemini-pro",
            "priority": 3,
        })

    # Priority 4: Fallback to Ollama even if initially unavailable
    if not ollama_available:
        models.append({
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "priority": 4,
        })

    # If nothing is configured at all, still try Ollama
    if not models:
        models.append({
            "provider": "ollama",
            "model": OLLAMA_MODEL,
            "priority": 1,
        })

    return sorted(models, key=lambda m: m["priority"])
