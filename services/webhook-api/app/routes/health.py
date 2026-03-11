"""Health check endpoint."""

import logging

import httpx

from fastapi import APIRouter

from app.config import settings
from app.db.database import check_database
from app.services.rate_limiter import check_redis
from app.schemas import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    db_ok = await check_database()
    redis_ok = await check_redis()

    # Check AI router
    ai_router_ok = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(f"{settings.ai_router_url}/health")
            ai_router_ok = resp.status_code == 200
    except Exception:
        pass

    overall = "healthy" if (db_ok and redis_ok) else "degraded"

    return HealthResponse(
        status=overall,
        service="webhook-api",
        database="connected" if db_ok else "disconnected",
        redis="connected" if redis_ok else "disconnected",
        ai_router="connected" if ai_router_ok else "disconnected",
    )
