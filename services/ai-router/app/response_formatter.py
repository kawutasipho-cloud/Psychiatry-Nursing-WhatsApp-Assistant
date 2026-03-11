"""Format AI responses before returning them."""

import logging

logger = logging.getLogger(__name__)


def format_response(result: dict, intent: dict) -> dict:
    """Format the AI response for delivery.

    Cleans up the response text and adds metadata.
    """
    response_text = result.get("response", "").strip()

    # Remove excessive whitespace
    while "\n\n\n" in response_text:
        response_text = response_text.replace("\n\n\n", "\n\n")

    return {
        "response": response_text,
        "model_used": result.get("model_used", "unknown"),
        "provider": result.get("provider", "unknown"),
        "tokens_used": result.get("tokens_used", 0),
        "intent": intent.get("intent", "general"),
        "success": True,
    }
