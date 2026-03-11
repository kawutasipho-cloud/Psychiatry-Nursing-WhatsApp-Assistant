# Deployment Guide

## Prerequisites

- Docker Engine 20.10+
- Docker Compose v2.0+
- Minimum 4GB RAM
- 10GB+ disk space (for AI models)

## Step-by-Step Deployment

### 1. Clone the Repository

```bash
git clone <repository-url>
cd whatsapp-ai-local
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set secure passwords:
```env
POSTGRES_PASSWORD=your_secure_password
REDIS_PASSWORD=your_secure_password
```

### 3. Build and Start

```bash
docker compose up --build -d
```

Or use the deploy script:
```bash
./scripts/deploy.sh
```

### 4. Pull AI Model

```bash
docker exec ai-chat-ollama ollama pull llama3.2:1b
```

### 5. Verify

Open http://localhost:8080 in your browser.

Check health:
```bash
./scripts/healthcheck.sh
```

## Model Options

| Model | Size | Speed | Quality |
|-------|------|-------|---------|
| llama3.2:1b | ~1GB | Fast | Good for simple tasks |
| llama3.2:3b | ~2GB | Medium | Better quality |
| mistral | ~4GB | Medium | Good general purpose |
| codellama | ~4GB | Medium | Best for code tasks |

Change model in `.env`:
```env
OLLAMA_MODEL=llama3.2:3b
```

Then restart: `docker compose restart ai-router`

## Updating

```bash
docker compose down
git pull
docker compose up --build -d
```

## Backup

### Database
```bash
docker exec ai-chat-postgres pg_dump -U ai_chat_user ai_chat > database/backups/backup_$(date +%Y%m%d).sql
```

### Restore
```bash
docker exec -i ai-chat-postgres psql -U ai_chat_user ai_chat < database/backups/backup_YYYYMMDD.sql
```

## Stopping

```bash
# Stop services (keep data)
docker compose down

# Stop and remove all data
docker compose down -v
rm -rf volumes/postgres/* volumes/redis/* volumes/ollama/*
```
