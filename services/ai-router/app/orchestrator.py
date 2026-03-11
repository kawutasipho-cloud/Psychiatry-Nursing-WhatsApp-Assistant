"""Orchestrator that coordinates intent detection, model selection, and response generation."""

import logging

from app.intent_detector import detect_intent
from app.model_selector import select_model
from app.clients import ollama_client, deepseek_client, gemini_client
from app.response_formatter import format_response
from app.fallback import get_fallback_response

logger = logging.getLogger(__name__)


async def process_request(message: str, session_id: str, history: list[dict] | None = None) -> dict:
    """Process a chat request through the AI pipeline.

    1. Detect intent
    2. Select model(s)
    3. Try models in priority order
    4. Format and return response
    """
    # Step 1: Detect intent
    intent = detect_intent(message)
    logger.info(f"Detected intent: {intent['intent']} (confidence: {intent['confidence']})")

    # Step 2: Check Ollama availability
    ollama_available = await ollama_client.is_available()
    if not ollama_available:
        logger.warning("Ollama is not available, will try alternative models")

    # Step 3: Select models
    models = select_model(intent, ollama_available)
    logger.info(f"Model priority: {[m['provider'] for m in models]}")

    # Step 4: Try each model in order
    context = history or []
    for model_config in models:
        provider = model_config["provider"]
        logger.info(f"Trying provider: {provider}")

        result = None
        if provider == "ollama":
            result = await ollama_client.generate(message, model=model_config["model"], context=context)
        elif provider == "deepseek":
            result = await deepseek_client.generate(message, context=context)
        elif provider == "gemini":
            result = await gemini_client.generate(message, context=context)

        if result and result.get("success") and result.get("response"):
            logger.info(f"Got response from {provider}")
            return format_response(result, intent)

        logger.warning(f"Provider {provider} failed: {result.get('error', 'unknown')}")

    # Step 5: All models failed — return fallback
    logger.error("All AI providers failed, using fallback response")
    return get_fallback_response(message, intent)
