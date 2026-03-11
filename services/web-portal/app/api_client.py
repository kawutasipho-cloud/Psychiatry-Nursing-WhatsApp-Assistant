"""API client for communicating with the Webhook API service."""

import logging
import os

import httpx

logger = logging.getLogger(__name__)

WEBHOOK_API_HOST = os.getenv("WEBHOOK_API_HOST", "webhook-api")
WEBHOOK_API_PORT = os.getenv("WEBHOOK_API_PORT", "8000")
WEBHOOK_API_URL = f"http://{WEBHOOK_API_HOST}:{WEBHOOK_API_PORT}"


async def send_message(message: str, session_id: str | None = None, user_id: str | None = None) -> dict:
    """Send a message to the webhook API."""
    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            payload = {"message": message}
            if session_id:
                payload["session_id"] = session_id
            if user_id:
                payload["user_id"] = user_id

            response = await client.post(
                f"{WEBHOOK_API_URL}/webhook-test",
                json=payload,
            )
            response.raise_for_status()
            return response.json()
    except Exception as e:
        logger.error(f"Error sending message to webhook API: {e}")
        return {
            "response": "Sorry, I'm having trouble connecting to the AI service. Please try again.",
            "session_id": session_id or "",
            "message_id": "",
            "model_used": "error",
            "response_time_ms": 0,
        }


async def get_sessions(user_id: str | None = None) -> list[dict]:
    """Get all chat sessions."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            params = {}
            if user_id:
                params["user_id"] = user_id
            response = await client.get(f"{WEBHOOK_API_URL}/sessions", params=params)
            response.raise_for_status()
            data = response.json()
            return data.get("sessions", [])
    except Exception as e:
        logger.error(f"Error getting sessions: {e}")
        return []


async def get_messages(session_id: str) -> list[dict]:
    """Get messages for a session."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{WEBHOOK_API_URL}/sessions/{session_id}/messages")
            response.raise_for_status()
            data = response.json()
            return data.get("messages", [])
    except Exception as e:
        logger.error(f"Error getting messages: {e}")
        return []


async def create_session(user_id: str | None = None, title: str = "New Chat") -> str | None:
    """Create a new chat session."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{WEBHOOK_API_URL}/sessions",
                json={"user_id": user_id, "title": title},
            )
            response.raise_for_status()
            data = response.json()
            return data.get("session_id")
    except Exception as e:
        logger.error(f"Error creating session: {e}")
        return None


async def delete_session(session_id: str) -> bool:
    """Delete a chat session."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.delete(f"{WEBHOOK_API_URL}/sessions/{session_id}")
            return response.status_code == 200
    except Exception as e:
        logger.error(f"Error deleting session: {e}")
        return False
