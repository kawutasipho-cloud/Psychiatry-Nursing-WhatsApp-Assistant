"""Ollama API client for local AI model inference."""

import logging
import os

import httpx

logger = logging.getLogger(__name__)

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "ollama")
OLLAMA_PORT = os.getenv("OLLAMA_PORT", "11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
OLLAMA_BASE_URL = f"http://{OLLAMA_HOST}:{OLLAMA_PORT}"


async def generate(prompt: str, model: str | None = None, context: list[dict] | None = None) -> dict:
    """Generate a response from Ollama."""
    model = model or OLLAMA_MODEL

    # Build messages array for chat endpoint
    messages = []
    if context:
        for msg in context:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
            })
    messages.append({"role": "user", "content": prompt})

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": model,
                    "messages": messages,
                    "stream": False,
                },
            )
            response.raise_for_status()
            data = response.json()

            return {
                "response": data.get("message", {}).get("content", ""),
                "model_used": model,
                "provider": "ollama",
                "tokens_used": data.get("eval_count", 0) + data.get("prompt_eval_count", 0),
                "success": True,
            }
    except httpx.ConnectError:
        logger.warning("Ollama is not available — connection refused")
        return {"response": "", "model_used": model, "provider": "ollama", "tokens_used": 0, "success": False, "error": "Ollama not available"}
    except httpx.TimeoutException:
        logger.warning("Ollama request timed out")
        return {"response": "", "model_used": model, "provider": "ollama", "tokens_used": 0, "success": False, "error": "Timeout"}
    except Exception as e:
        logger.error(f"Ollama error: {e}")
        return {"response": "", "model_used": model, "provider": "ollama", "tokens_used": 0, "success": False, "error": str(e)}


async def is_available() -> bool:
    """Check if Ollama is running and has models."""
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{OLLAMA_BASE_URL}/api/tags")
            return response.status_code == 200
    except Exception:
        return False


async def pull_model(model: str | None = None) -> bool:
    """Pull a model into Ollama."""
    model = model or OLLAMA_MODEL
    try:
        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(
                f"{OLLAMA_BASE_URL}/api/pull",
                json={"name": model, "stream": False},
            )
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Failed to pull model {model}: {e}")
        return False
