"""Input sanitization utilities."""

import html
import re


def sanitize_input(text: str) -> str:
    """Sanitize user input to prevent XSS and injection attacks."""
    # HTML entity encoding
    sanitized = html.escape(text)

    # Remove null bytes
    sanitized = sanitized.replace("\x00", "")

    # Limit consecutive whitespace
    sanitized = re.sub(r"\s{10,}", " " * 10, sanitized)

    return sanitized.strip()


def sanitize_session_id(session_id: str) -> str:
    """Validate and sanitize a session ID (UUID format)."""
    uuid_pattern = re.compile(
        r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
        re.IGNORECASE,
    )
    if uuid_pattern.match(session_id):
        return session_id.lower()
    raise ValueError(f"Invalid session ID format: {session_id}")
