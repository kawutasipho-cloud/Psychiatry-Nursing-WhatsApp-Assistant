"""Main FastAPI application for the Web Portal service."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import api_client
from app.session_manager import close_redis

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting Web Portal service...")
    yield
    logger.info("Shutting down Web Portal service...")
    await close_redis()


app = FastAPI(
    title="AI Chat Web Portal",
    description="ChatGPT-style web interface",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# Templates
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Render the main chat interface."""
    return templates.TemplateResponse("chat.html", {"request": request})


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "web-portal"}


# ============================================
# API proxy endpoints (called by frontend JS)
# ============================================

@app.post("/chat/send")
async def send_message(request: Request):
    """Send a message and get AI response."""
    body = await request.json()
    message = body.get("message", "").strip()
    session_id = body.get("session_id")

    if not message:
        return JSONResponse({"error": "Message cannot be empty"}, status_code=400)

    result = await api_client.send_message(
        message=message,
        session_id=session_id,
    )
    return JSONResponse(result)


@app.get("/chat/sessions")
async def list_sessions():
    """List all chat sessions."""
    sessions = await api_client.get_sessions()
    return JSONResponse({"sessions": sessions})


@app.post("/chat/sessions")
async def create_session(request: Request):
    """Create a new chat session."""
    body = await request.json()
    title = body.get("title", "New Chat")
    session_id = await api_client.create_session(title=title)
    return JSONResponse({"session_id": session_id})


@app.get("/chat/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    """Get messages for a session."""
    messages = await api_client.get_messages(session_id)
    return JSONResponse({"messages": messages})


@app.delete("/chat/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session."""
    success = await api_client.delete_session(session_id)
    return JSONResponse({"success": success})
