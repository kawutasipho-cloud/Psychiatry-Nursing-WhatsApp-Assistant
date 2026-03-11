"""Gemini API client (optional external model)."""

import logging
import os

import httpx

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_API_URL = os.getenv(
    "GEMINI_API_URL",
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent",
)


async def generate(prompt: str, context: list[dict] | None = None) -> dict:
    """Generate a response from Gemini API."""
    if not GEMINI_API_KEY:
        return {"response": "", "model_used": "gemini-pro", "provider": "gemini", "tokens_used": 0, "success": False, "error": "API key not configured"}

    # Build contents for Gemini API
    contents = []
    if context:
        for msg in context:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg.get("content", "")}],
            })
    contents.append({
        "role": "user",
        "parts": [{"text": prompt}],
    })

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                json={"contents": contents},
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
            data = response.json()

            content = (
                data.get("candidates", [{}])[0]
                .get("content", {})
                .get("parts", [{}])[0]
                .get("text", "")
            )

            return {
                "response": content,
                "model_used": "gemini-pro",
                "provider": "gemini",
                "tokens_used": 0,
                "success": True,
            }
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        return {"response": "", "model_used": "gemini-pro", "provider": "gemini", "tokens_used": 0, "success": False, "error": str(e)}


def is_configured() -> bool:
    """Check if Gemini API is configured."""
    return bool(GEMINI_API_KEY)
