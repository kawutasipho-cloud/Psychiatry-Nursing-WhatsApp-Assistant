"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ============================================
# Request Schemas
# ============================================

class WebhookRequest(BaseModel):
    """Incoming webhook message request."""
    message: str = Field(..., min_length=1, max_length=10000, description="User message")
    session_id: Optional[str] = Field(None, description="Chat session ID")
    user_id: Optional[str] = Field(None, description="User ID")


class CreateSessionRequest(BaseModel):
    """Request to create a new chat session."""
    user_id: Optional[str] = None
    title: Optional[str] = "New Chat"


# ============================================
# Response Schemas
# ============================================

class WebhookResponse(BaseModel):
    """Webhook response with AI reply."""
    response: str
    session_id: str
    message_id: str
    model_used: str = ""
    response_time_ms: int = 0


class MessageResponse(BaseModel):
    """Single message response."""
    id: str
    session_id: str
    role: str
    content: str
    model_used: Optional[str] = None
    created_at: datetime


class SessionResponse(BaseModel):
    """Chat session response."""
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message: Optional[str] = None


class SessionListResponse(BaseModel):
    """List of chat sessions."""
    sessions: list[SessionResponse]


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    service: str
    database: str = "unknown"
    redis: str = "unknown"
    ai_router: str = "unknown"
