"""Intent detection for incoming messages."""

import logging

logger = logging.getLogger(__name__)

# Intent categories
INTENTS = {
    "greeting": ["hello", "hi", "hey", "good morning", "good afternoon", "good evening", "howdy", "greetings"],
    "farewell": ["bye", "goodbye", "see you", "take care", "later", "ciao"],
    "question": ["what", "why", "how", "when", "where", "who", "which", "can you", "could you", "do you"],
    "code": ["code", "program", "function", "debug", "error", "syntax", "compile", "python", "javascript", "api"],
    "creative": ["write", "create", "compose", "draft", "generate", "story", "poem", "essay"],
    "analysis": ["analyze", "explain", "compare", "summarize", "review", "evaluate"],
    "math": ["calculate", "compute", "solve", "equation", "formula", "math"],
    "general": [],
}


def detect_intent(message: str) -> dict:
    """Detect the intent of a message.

    Returns a dict with:
        - intent: str (the detected intent category)
        - confidence: float (0.0 to 1.0)
        - requires_reasoning: bool
    """
    message_lower = message.lower().strip()

    # Check each intent category
    best_intent = "general"
    best_score = 0.0

    for intent, keywords in INTENTS.items():
        if not keywords:
            continue
        matches = sum(1 for kw in keywords if kw in message_lower)
        if matches > 0:
            score = min(matches / max(len(keywords) * 0.3, 1), 1.0)
            if score > best_score:
                best_score = score
                best_intent = intent

    # Check if it's a question (by punctuation)
    if message_lower.endswith("?") and best_intent == "general":
        best_intent = "question"
        best_score = max(best_score, 0.6)

    # Determine if reasoning is needed
    requires_reasoning = best_intent in ("code", "analysis", "math", "question")

    # Check message length — longer messages likely need more processing
    if len(message) > 500:
        requires_reasoning = True

    return {
        "intent": best_intent,
        "confidence": round(best_score, 2) if best_score > 0 else 0.5,
        "requires_reasoning": requires_reasoning,
    }
