"""Test webhook route — additional test/debug endpoints."""

import logging

from fastapi import APIRouter

from app.services.chat_service import (
    create_session,
    delete_session,
    get_messages,
    get_or_create_user,
    get_sessions,
    update_session_title,
)
from app.schemas import CreateSessionRequest, SessionListResponse, SessionResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=SessionListResponse)
async def list_sessions(user_id: str | None = None):
    """List all chat sessions."""
    resolved_user_id = await get_or_create_user(user_id)
    sessions = await get_sessions(resolved_user_id)
    return SessionListResponse(
        sessions=[
            SessionResponse(
                id=s["id"],
                title=s["title"],
                created_at=s["created_at"],
                updated_at=s["updated_at"],
                message_count=s["message_count"],
                last_message=s["last_message"],
            )
            for s in sessions
        ]
    )


@router.post("", response_model=dict)
async def create_new_session(payload: CreateSessionRequest):
    """Create a new chat session."""
    resolved_user_id = await get_or_create_user(payload.user_id)
    session_id = await create_session(resolved_user_id, title=payload.title or "New Chat")
    return {"session_id": session_id}


@router.get("/{session_id}/messages")
async def get_session_messages(session_id: str):
    """Get all messages in a session."""
    messages = await get_messages(session_id)
    return {"messages": messages}


@router.put("/{session_id}/title")
async def rename_session(session_id: str, title: str):
    """Rename a chat session."""
    await update_session_title(session_id, title)
    return {"status": "ok"}


@router.delete("/{session_id}")
async def remove_session(session_id: str):
    """Delete a chat session."""
    await delete_session(session_id)
    return {"status": "ok"}
