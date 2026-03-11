"""Main FastAPI application for the AI Router service."""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from app.orchestrator import process_request
from app.clients import ollama_client

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting AI Router service...")
    # Try to pull model on startup
    ollama_available = await ollama_client.is_available()
    if ollama_available:
        logger.info("Ollama is available, attempting to pull model...")
        model = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
        pulled = await ollama_client.pull_model(model)
        if pulled:
            logger.info(f"Model {model} is ready")
        else:
            logger.warning(f"Could not pull model {model} — it may need to be pulled manually")
    else:
        logger.warning("Ollama is not yet available — model will be pulled on first request")
    yield
    logger.info("Shutting down AI Router service...")


app = FastAPI(
    title="AI Router",
    description="AI model routing and orchestration service",
    version="1.0.0",
    lifespan=lifespan,
)


class RouteRequest(BaseModel):
    message: str
    session_id: str = ""
    history: list[dict] = []


class RouteResponse(BaseModel):
    response: str
    model_used: str = ""
    provider: str = ""
    tokens_used: int = 0
    intent: str = ""
    success: bool = True


@app.post("/route", response_model=RouteResponse)
async def route_message(request: RouteRequest):
    """Route a message through the AI pipeline."""
    result = await process_request(
        message=request.message,
        session_id=request.session_id,
        history=request.history,
    )
    return RouteResponse(**result)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    ollama_ok = await ollama_client.is_available()
    return {
        "status": "healthy",
        "service": "ai-router",
        "ollama": "connected" if ollama_ok else "disconnected",
    }


@app.get("/")
async def root():
    """Root endpoint."""
    return {"service": "ai-router", "status": "running"}
