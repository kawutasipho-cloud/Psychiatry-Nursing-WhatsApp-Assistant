"""Chat service for managing conversations and messages."""

import logging
import time
import uuid
from typing import Optional

import httpx

from app.config import settings
from app.db.database import get_connection

logger = logging.getLogger(__name__)


async def get_or_create_user(user_id: Optional[str] = None) -> str:
    """Get existing user or create default user. Returns user UUID."""
    async with get_connection() as conn:
        if user_id:
            row = await conn.fetchrow(
                "SELECT id FROM users WHERE id::text = $1 AND is_active = TRUE",
                user_id,
            )
            if row:
                return str(row["id"])

        # Get or create default user
        row = await conn.fetchrow(
            "SELECT id FROM users WHERE username = 'default_user'"
        )
        if row:
            return str(row["id"])

        new_id = str(uuid.uuid4())
        await conn.execute(
            "INSERT INTO users (id, username, display_name) VALUES ($1, $2, $3)",
            uuid.UUID(new_id),
            "default_user",
            "User",
        )
        return new_id


async def create_session(user_id: str, title: str = "New Chat") -> str:
    """Create a new chat session. Returns session UUID."""
    session_id = str(uuid.uuid4())
    async with get_connection() as conn:
        await conn.execute(
            """INSERT INTO chat_sessions (id, user_id, title)
               VALUES ($1, $2, $3)""",
            uuid.UUID(session_id),
            uuid.UUID(user_id),
            title,
        )
    return session_id


async def get_sessions(user_id: str) -> list[dict]:
    """Get all chat sessions for a user."""
    async with get_connection() as conn:
        rows = await conn.fetch(
            """SELECT cs.id, cs.title, cs.created_at, cs.updated_at,
                      COUNT(m.id) as message_count,
                      (SELECT content FROM messages
                       WHERE session_id = cs.id
                       ORDER BY created_at DESC LIMIT 1) as last_message
               FROM chat_sessions cs
               LEFT JOIN messages m ON m.session_id = cs.id
               WHERE cs.user_id = $1 AND cs.is_active = TRUE
               GROUP BY cs.id
               ORDER BY cs.updated_at DESC""",
            uuid.UUID(user_id),
        )
        return [
            {
                "id": str(row["id"]),
                "title": row["title"],
                "created_at": row["created_at"].isoformat(),
                "updated_at": row["updated_at"].isoformat(),
                "message_count": row["message_count"],
                "last_message": row["last_message"],
            }
            for row in rows
        ]


async def get_messages(session_id: str) -> list[dict]:
    """Get all messages in a session."""
    async with get_connection() as conn:
        rows = await conn.fetch(
            """SELECT id, session_id, role, content, model_used, created_at
               FROM messages
               WHERE session_id = $1
               ORDER BY created_at ASC""",
            uuid.UUID(session_id),
        )
        return [
            {
                "id": str(row["id"]),
                "session_id": str(row["session_id"]),
                "role": row["role"],
                "content": row["content"],
                "model_used": row["model_used"],
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ]


async def save_message(
    session_id: str,
    role: str,
    content: str,
    model_used: str = "",
    tokens_used: int = 0,
    response_time_ms: int = 0,
) -> str:
    """Save a message to the database. Returns message UUID."""
    message_id = str(uuid.uuid4())
    async with get_connection() as conn:
        await conn.execute(
            """INSERT INTO messages (id, session_id, role, content, model_used, tokens_used, response_time_ms)
               VALUES ($1, $2, $3, $4, $5, $6, $7)""",
            uuid.UUID(message_id),
            uuid.UUID(session_id),
            role,
            content,
            model_used,
            tokens_used,
            response_time_ms,
        )
        # Update session updated_at
        await conn.execute(
            "UPDATE chat_sessions SET updated_at = NOW() WHERE id = $1",
            uuid.UUID(session_id),
        )
    return message_id


async def update_session_title(session_id: str, title: str) -> None:
    """Update a session's title."""
    async with get_connection() as conn:
        await conn.execute(
            "UPDATE chat_sessions SET title = $1, updated_at = NOW() WHERE id = $2",
            title,
            uuid.UUID(session_id),
        )


async def delete_session(session_id: str) -> None:
    """Soft-delete a chat session."""
    async with get_connection() as conn:
        await conn.execute(
            "UPDATE chat_sessions SET is_active = FALSE WHERE id = $1",
            uuid.UUID(session_id),
        )


async def call_ai_router(message: str, session_id: str, history: list[dict]) -> dict:
    """Call the AI router service to get a response."""
    start_time = time.time()
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{settings.ai_router_url}/route",
                json={
                    "message": message,
                    "session_id": session_id,
                    "history": history[-20:],  # Send last 20 messages for context
                },
            )
            response.raise_for_status()
            result = response.json()
            elapsed_ms = int((time.time() - start_time) * 1000)
            result["response_time_ms"] = elapsed_ms
            return result
    except httpx.TimeoutException:
        logger.error("AI router request timed out")
        return {
            "response": "I'm sorry, the AI model is taking too long to respond. Please try again.",
            "model_used": "error",
            "tokens_used": 0,
            "response_time_ms": int((time.time() - start_time) * 1000),
        }
    except Exception as e:
        logger.error(f"AI router error: {e}")
        return {
            "response": "I'm sorry, I encountered an error processing your request. Please try again.",
            "model_used": "error",
            "tokens_used": 0,
            "response_time_ms": int((time.time() - start_time) * 1000),
        }


async def process_message(
    message: str,
    session_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> dict:
    """Process an incoming message: save it, get AI response, save response."""
    # Get or create user
    resolved_user_id = await get_or_create_user(user_id)

    # Get or create session
    if not session_id:
        session_id = await create_session(resolved_user_id, title=message[:50])
    else:
        # Verify session exists
        async with get_connection() as conn:
            row = await conn.fetchrow(
                "SELECT id FROM chat_sessions WHERE id = $1 AND is_active = TRUE",
                uuid.UUID(session_id),
            )
            if not row:
                session_id = await create_session(resolved_user_id, title=message[:50])

    # Save user message
    await save_message(session_id, "user", message)

    # Get conversation history
    history = await get_messages(session_id)

    # Call AI router
    ai_result = await call_ai_router(message, session_id, history)

    # Save assistant response
    assistant_msg_id = await save_message(
        session_id,
        "assistant",
        ai_result.get("response", "No response"),
        model_used=ai_result.get("model_used", ""),
        tokens_used=ai_result.get("tokens_used", 0),
        response_time_ms=ai_result.get("response_time_ms", 0),
    )

    # Auto-title session if it's the first message pair
    if len(history) <= 1:
        title = message[:80] if len(message) > 80 else message
        await update_session_title(session_id, title)

    return {
        "response": ai_result.get("response", "No response"),
        "session_id": session_id,
        "message_id": assistant_msg_id,
        "model_used": ai_result.get("model_used", ""),
        "response_time_ms": ai_result.get("response_time_ms", 0),
    }
