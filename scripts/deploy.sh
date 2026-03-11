#!/bin/bash
# ===========================================
# AI Chat System - Deployment Script
# ===========================================

set -e

echo "=========================================="
echo "  AI Chat System - Deployment"
echo "=========================================="

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! docker compose version &> /dev/null && ! command -v docker-compose &> /dev/null; then
    echo "ERROR: Docker Compose is not available. Please install Docker Compose."
    exit 1
fi

# Check for .env file
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "WARNING: .env file not found. Copying from .env.example..."
    cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
    echo "Please update .env with your configuration before running again."
fi

# Create volume directories
echo "Creating volume directories..."
mkdir -p "$PROJECT_DIR/volumes/postgres"
mkdir -p "$PROJECT_DIR/volumes/redis"
mkdir -p "$PROJECT_DIR/volumes/ollama"

# Build and start services
echo "Building and starting services..."
cd "$PROJECT_DIR"

docker compose down --remove-orphans 2>/dev/null || true
docker compose up --build -d

echo ""
echo "Waiting for services to start..."
sleep 10

# Check service health
echo ""
echo "Checking service health..."
echo "-------------------------------------------"

check_service() {
    local name=$1
    local url=$2
    if curl -sf "$url" > /dev/null 2>&1; then
        echo "  [OK]    $name"
    else
        echo "  [WAIT]  $name (may still be starting)"
    fi
}

check_service "Nginx"       "http://localhost:8080/nginx-health"
check_service "Web Portal"  "http://localhost:8080/"
check_service "Webhook API" "http://localhost:8080/api/health"

echo "-------------------------------------------"
echo ""
echo "Pulling Ollama model (this may take a few minutes)..."
docker exec ai-chat-ollama ollama pull llama3.2:1b 2>/dev/null || echo "  Model pull will happen on first request"

echo ""
echo "=========================================="
echo "  Deployment Complete!"
echo "  Open: http://localhost:8080"
echo "=========================================="
