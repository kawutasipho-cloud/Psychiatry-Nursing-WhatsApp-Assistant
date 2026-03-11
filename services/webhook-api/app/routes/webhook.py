"""Webhook route handlers."""

import logging

from fastapi import APIRouter, Request, HTTPException

from app.schemas import WebhookRequest, WebhookResponse
from app.services.chat_service import process_message
from app.services.rate_limiter import check_rate_limit
from app.utils.sanitizer import sanitize_input

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/webhook", response_model=WebhookResponse)
async def webhook(request: Request, payload: WebhookRequest):
    """Production webhook endpoint."""
    client_ip = request.client.host if request.client else "unknown"

    # Rate limiting
    if not await check_rate_limit(client_ip):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    sanitized_message = sanitize_input(payload.message)
    if not sanitized_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    result = await process_message(
        message=sanitized_message,
        session_id=payload.session_id,
        user_id=payload.user_id,
    )

    return WebhookResponse(**result)


@router.post("/webhook-test", response_model=WebhookResponse)
async def webhook_test(request: Request, payload: WebhookRequest):
    """Test webhook endpoint (used by the Web UI)."""
    sanitized_message = sanitize_input(payload.message)
    if not sanitized_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    result = await process_message(
        message=sanitized_message,
        session_id=payload.session_id,
        user_id=payload.user_id,
    )

    return WebhookResponse(**result)
