# Architecture

## System Overview

The AI Chat System is a microservices-based architecture running entirely in Docker containers. All services communicate over an internal Docker network (`ai-chat-network`).

## Service Architecture

### Nginx (Reverse Proxy)
- Entry point for all traffic on port 8080
- Routes `/` to the Web Portal
- Routes `/api/*` to the Webhook API
- Handles gzip compression and request proxying

### Web Portal
- FastAPI application serving the ChatGPT-style web interface
- Serves HTML templates with Jinja2
- Serves static CSS/JS assets
- Proxies API calls to the Webhook API
- Caches session data in Redis

### Webhook API
- Core REST API for all chat operations
- Manages chat sessions and message persistence in PostgreSQL
- Forwards AI requests to the AI Router
- Implements Redis-based rate limiting
- Input sanitization for security

### AI Router
- Intelligent model routing and orchestration
- Intent detection for incoming messages
- Model selection based on availability and configuration
- Priority: Ollama (local) -> DeepSeek -> Gemini -> Fallback
- Response formatting and error handling

### Worker
- Background task processing
- Conversation summarization for memory compression
- Model usage analytics logging
- Old data cleanup

### PostgreSQL
- Primary data store for all persistent data
- Tables: users, chat_sessions, messages, conversation_memory, model_usage_logs
- UUID primary keys with proper indexing

### Redis
- Session caching (DB 1)
- Rate limiting (DB 0)
- Worker task data (DB 2)
- Temporary memory storage

### Ollama
- Local AI model server
- Persistent model storage via Docker volume
- Supports multiple models (llama3.2, mistral, etc.)

## Data Flow

```
User Browser
    │
    ▼
Nginx (:8080)
    │
    ├── GET /  ──────────► Web Portal ──► HTML/CSS/JS
    │
    └── POST /api/webhook-test
            │
            ▼
        Webhook API
            │
            ├── Save user message ──► PostgreSQL
            │
            ├── Call AI Router ────► AI Router
            │                           │
            │                           ├── Intent Detection
            │                           ├── Model Selection
            │                           └── Generate Response
            │                                   │
            │                                   ├── Ollama (local)
            │                                   ├── DeepSeek (optional)
            │                                   └── Gemini (optional)
            │
            ├── Save AI response ──► PostgreSQL
            │
            └── Return response ──► Browser
```

## Network Architecture

All services run on the `ai-chat-network` Docker bridge network. Only Nginx exposes a port externally (8080). All inter-service communication happens over internal container networking.

## Security

- No secrets hardcoded; all loaded from `.env`
- Input sanitization on all user inputs
- Redis-based rate limiting
- PostgreSQL parameterized queries (via asyncpg)
- Internal-only service ports
