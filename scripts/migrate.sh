#!/bin/bash
# ===========================================
# AI Chat System - Database Migration Script
# ===========================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Load environment variables
if [ -f "$PROJECT_DIR/.env" ]; then
    set -a
    source "$PROJECT_DIR/.env"
    set +a
fi

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_PORT="${POSTGRES_PORT:-5432}"
POSTGRES_DB="${POSTGRES_DB:-ai_chat}"
POSTGRES_USER="${POSTGRES_USER:-ai_chat_user}"

echo "=========================================="
echo "  Database Migration"
echo "=========================================="
echo "  Host: $POSTGRES_HOST:$POSTGRES_PORT"
echo "  Database: $POSTGRES_DB"
echo "  User: $POSTGRES_USER"
echo "=========================================="

# Run init.sql
echo "Running init.sql..."
docker exec -i ai-chat-postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" < "$PROJECT_DIR/database/init.sql"

# Run migration files in order
MIGRATIONS_DIR="$PROJECT_DIR/database/migrations"
if [ -d "$MIGRATIONS_DIR" ] && [ "$(ls -A "$MIGRATIONS_DIR"/*.sql 2>/dev/null)" ]; then
    echo "Running migrations..."
    for migration in "$MIGRATIONS_DIR"/*.sql; do
        echo "  Applying: $(basename "$migration")"
        docker exec -i ai-chat-postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" < "$migration"
    done
else
    echo "No migration files found."
fi

echo ""
echo "Migration complete!"
