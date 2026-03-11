"""DeepSeek API client (optional external model)."""

import logging
import os

import httpx

logger = logging.getLogger(__name__)

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_API_URL = os.getenv("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")


async def generate(prompt: str, context: list[dict] | None = None) -> dict:
    """Generate a response from DeepSeek API."""
    if not DEEPSEEK_API_KEY:
        return {"response": "", "model_used": "deepseek", "provider": "deepseek", "tokens_used": 0, "success": False, "error": "API key not configured"}

    messages = []
    if context:
        for msg in context:
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
            })
    messages.append({"role": "user", "content": prompt})

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                DEEPSEEK_API_URL,
                json={
                    "model": "deepseek-chat",
                    "messages": messages,
                    "temperature": 0.7,
                    "max_tokens": 2048,
                },
                headers={
                    "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                    "Content-Type": "application/json",
                },
            )
            response.raise_for_status()
            data = response.json()

            content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = data.get("usage", {})

            return {
                "response": content,
                "model_used": "deepseek-chat",
                "provider": "deepseek",
                "tokens_used": usage.get("total_tokens", 0),
                "success": True,
            }
    except Exception as e:
        logger.error(f"DeepSeek error: {e}")
        return {"response": "", "model_used": "deepseek-chat", "provider": "deepseek", "tokens_used": 0, "success": False, "error": str(e)}


def is_configured() -> bool:
    """Check if DeepSeek API is configured."""
    return bool(DEEPSEEK_API_KEY)
