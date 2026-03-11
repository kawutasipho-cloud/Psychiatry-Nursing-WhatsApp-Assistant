# AI Chat System

A fully self-contained, dockerized AI chat system with a ChatGPT-style web interface. Runs entirely locally using Docker Compose, FastAPI, PostgreSQL, Redis, and Ollama for local AI inference.

## Features

- **ChatGPT-Style Interface** — Clean, modern chat UI with sidebar, message bubbles, markdown rendering, typing indicators, and session management
- **Local AI Models** — Powered by Ollama for fully offline AI inference
- **Multiple Model Support** — Routes to Ollama (primary), DeepSeek API (optional), Gemini API (optional) with automatic fallback
- **Conversation Persistence** — All messages stored in PostgreSQL with full session history
- **Session Management** — Create, switch, and delete chat sessions
- **Background Processing** — Worker service for conversation summarization and analytics
- **Rate Limiting** — Redis-based rate limiting for API protection
- **Health Monitoring** — Built-in health checks for all services
- **Fully Dockerized** — All 8 containers orchestrated with Docker Compose

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  localhost:8080                       │
│                    (Nginx)                            │
│              ┌────────┬──────────┐                   │
│              │   /    │  /api/*  │                   │
│              ▼        ▼          │                   │
│         Web Portal  Webhook API  │                   │
│              │        │          │                   │
│              │        ▼          │                   │
│              │    AI Router ─────┤                   │
│              │    │  │  │       │                   │
│              │    ▼  ▼  ▼       │                   │
│              │  Ollama/DeepSeek/ │                   │
│              │  Gemini          │                   │
│              │                   │                   │
│         ┌────┴────┐  ┌────────┐ │                   │
│         │PostgreSQL│  │ Redis  │ │                   │
│         └─────────┘  └────────┘ │                   │
│                                  │                   │
│         Worker (background)      │                   │
└─────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) (v20.10+)
- [Docker Compose](https://docs.docker.com/compose/install/) (v2.0+)
- At least 4GB of RAM available for containers

### 1. Clone and Configure

```bash
git clone <repository-url>
cd whatsapp-ai-local

# Review and customize environment variables (optional)
cp .env.example .env
nano .env
```

### 2. Start the System

```bash
docker compose up --build
```

Or use the deploy script:

```bash
./scripts/deploy.sh
```

### 3. Pull an AI Model

On first run, you need to pull an Ollama model:

```bash
docker exec ai-chat-ollama ollama pull llama3.2:1b
```

For a more capable (but larger) model:

```bash
docker exec ai-chat-ollama ollama pull llama3.2:3b
```

### 4. Open the Chat Interface

Navigate to: **http://localhost:8080**

## Services

| Service | Container | Port | Description |
|---------|-----------|------|-------------|
| Nginx | ai-chat-nginx | 8080 | Reverse proxy & entry point |
| Web Portal | ai-chat-web-portal | 8000 (internal) | ChatGPT-style web UI |
| Webhook API | ai-chat-webhook-api | 8000 (internal) | REST API for chat operations |
| AI Router | ai-chat-ai-router | 8000 (internal) | AI model routing & orchestration |
| Worker | ai-chat-worker | — | Background task processing |
| PostgreSQL | ai-chat-postgres | 5432 (internal) | Conversation database |
| Redis | ai-chat-redis | 6379 (internal) | Caching & rate limiting |
| Ollama | ai-chat-ollama | 11434 (internal) | Local AI model server |

## API Endpoints

### Webhook API (via `/api/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/webhook` | Production webhook (rate limited) |
| POST | `/api/webhook-test` | Test webhook (used by Web UI) |
| GET | `/api/health` | Health check |
| GET | `/api/sessions` | List chat sessions |
| POST | `/api/sessions` | Create new session |
| GET | `/api/sessions/{id}/messages` | Get session messages |
| DELETE | `/api/sessions/{id}` | Delete a session |

### Request Format

```json
{
  "message": "Hello, how are you?",
  "session_id": "optional-uuid",
  "user_id": "optional-uuid"
}
```

### Response Format

```json
{
  "response": "I'm doing well! How can I help you?",
  "session_id": "uuid",
  "message_id": "uuid",
  "model_used": "llama3.2:1b",
  "response_time_ms": 1234
}
```

## Configuration

All configuration is managed through the `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `POSTGRES_PASSWORD` | (required) | PostgreSQL password |
| `REDIS_PASSWORD` | (required) | Redis password |
| `OLLAMA_MODEL` | `llama3.2:1b` | Default Ollama model |
| `DEEPSEEK_API_KEY` | (optional) | DeepSeek API key |
| `GEMINI_API_KEY` | (optional) | Google Gemini API key |
| `RATE_LIMIT_REQUESTS` | `60` | Requests per window |
| `RATE_LIMIT_WINDOW` | `60` | Rate limit window (seconds) |
| `NGINX_PORT` | `8080` | External port |

## Optional External AI Models

The system works fully offline with Ollama. Optionally, you can add external AI providers:

### DeepSeek
```env
DEEPSEEK_API_KEY=your_api_key_here
```

### Google Gemini
```env
GEMINI_API_KEY=your_api_key_here
```

Model routing priority: Ollama -> DeepSeek -> Gemini -> Fallback

## Management Scripts

```bash
# Deploy/rebuild the system
./scripts/deploy.sh

# Run database migrations
./scripts/migrate.sh

# Check health of all services
./scripts/healthcheck.sh
```

## Useful Commands

```bash
# View logs for all services
docker compose logs -f

# View logs for a specific service
docker compose logs -f webhook-api

# Restart a specific service
docker compose restart ai-router

# Stop all services
docker compose down

# Stop and remove all data
docker compose down -v

# List available Ollama models
docker exec ai-chat-ollama ollama list

# Pull a new model
docker exec ai-chat-ollama ollama pull mistral
```

## Troubleshooting

**AI not responding?**
- Check if Ollama has a model: `docker exec ai-chat-ollama ollama list`
- Pull a model if none: `docker exec ai-chat-ollama ollama pull llama3.2:1b`

**Services not starting?**
- Check logs: `docker compose logs`
- Ensure ports aren't in use: `lsof -i :8080`

**Database issues?**
- Check PostgreSQL: `docker exec ai-chat-postgres pg_isready`
- View DB logs: `docker compose logs postgres`

## License

MIT
