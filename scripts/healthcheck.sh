#!/bin/bash
# ===========================================
# AI Chat System - Health Check Script
# ===========================================

echo "=========================================="
echo "  AI Chat System - Health Check"
echo "=========================================="
echo ""

# Check Docker containers
echo "Container Status:"
echo "-------------------------------------------"
docker ps --filter "name=ai-chat-" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" 2>/dev/null || echo "Docker is not running"
echo ""

# Check service endpoints
echo "Service Health:"
echo "-------------------------------------------"

check_service() {
    local name=$1
    local url=$2
    local response
    response=$(curl -sf -w "%{http_code}" -o /dev/null "$url" 2>/dev/null)
    if [ "$response" = "200" ]; then
        echo "  [HEALTHY]    $name"
    else
        echo "  [UNHEALTHY]  $name (HTTP $response)"
    fi
}

check_service "Nginx (localhost:8080)"       "http://localhost:8080/nginx-health"
check_service "Web Portal"                   "http://localhost:8080/"
check_service "Webhook API"                  "http://localhost:8080/api/health"

echo ""

# Check Ollama models
echo "Ollama Models:"
echo "-------------------------------------------"
docker exec ai-chat-ollama ollama list 2>/dev/null || echo "  Ollama not available"

echo ""
echo "=========================================="
