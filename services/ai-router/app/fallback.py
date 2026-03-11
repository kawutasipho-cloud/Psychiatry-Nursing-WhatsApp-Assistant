"""Fallback responses when all AI models are unavailable."""

import logging
import random

logger = logging.getLogger(__name__)

FALLBACK_RESPONSES = {
    "greeting": [
        "Hello! I'm currently having trouble connecting to my AI models, but I'm here to help once they're back online.",
        "Hi there! My AI backend is temporarily unavailable. Please try again in a moment.",
    ],
    "farewell": [
        "Goodbye! Sorry I couldn't help more — my AI models are currently offline.",
        "Take care! Please come back when the AI service is restored.",
    ],
    "general": [
        "I apologize, but I'm unable to process your request right now. All AI models are currently unavailable. Please ensure Ollama is running and try again.",
        "I'm sorry, but I can't generate a response at the moment. Please check that the Ollama service is running with a model loaded.",
        "My AI capabilities are temporarily offline. Please verify the Ollama container is running and has a model pulled (e.g., `docker exec ai-chat-ollama ollama pull llama3.2:1b`).",
    ],
}


def get_fallback_response(message: str, intent: dict) -> dict:
    """Get a fallback response when all AI providers fail."""
    intent_name = intent.get("intent", "general")
    responses = FALLBACK_RESPONSES.get(intent_name, FALLBACK_RESPONSES["general"])
    response_text = random.choice(responses)

    return {
        "response": response_text,
        "model_used": "fallback",
        "provider": "fallback",
        "tokens_used": 0,
        "success": True,
    }
