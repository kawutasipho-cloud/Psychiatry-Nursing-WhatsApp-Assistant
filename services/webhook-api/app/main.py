"""Main FastAPI application for the Webhook API service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db.database import get_pool, close_pool
from app.services.rate_limiter import close_redis
from app.routes import webhook, test_webhook, health

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Webhook API service...")
    # Initialize database pool
    await get_pool()
    logger.info("Database pool initialized")
    yield
    # Cleanup
    logger.info("Shutting down Webhook API service...")
    await close_pool()
    await close_redis()
    logger.info("Cleanup complete")


app = FastAPI(
    title="AI Chat Webhook API",
    description="Webhook API for the AI Chat System",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(webhook.router)
app.include_router(test_webhook.router)
app.include_router(health.router)


@app.get("/")
async def root():
    """Root endpoint."""
    return {"service": "webhook-api", "status": "running"}
