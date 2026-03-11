# API Specification

## Base URL

All API endpoints are accessible through the Nginx reverse proxy:

```
http://localhost:8080/api/
```

## Endpoints

### POST /api/webhook

Production webhook endpoint with rate limiting.

**Request Body:**
```json
{
  "message": "string (required, 1-10000 chars)",
  "session_id": "string (optional, UUID format)",
  "user_id": "string (optional, UUID format)"
}
```

**Response (200):**
```json
{
  "response": "AI generated response text",
  "session_id": "uuid",
  "message_id": "uuid",
  "model_used": "llama3.2:1b",
  "response_time_ms": 1234
}
```

**Error (429):**
```json
{
  "detail": "Rate limit exceeded"
}
```

### POST /api/webhook-test

Test webhook endpoint (used by the Web UI). Same request/response as `/webhook` but without rate limiting.

### GET /api/health

Health check endpoint.

**Response (200):**
```json
{
  "status": "healthy",
  "service": "webhook-api",
  "database": "connected",
  "redis": "connected",
  "ai_router": "connected"
}
```

### GET /api/sessions

List all chat sessions.

**Query Parameters:**
- `user_id` (optional): Filter by user ID

**Response (200):**
```json
{
  "sessions": [
    {
      "id": "uuid",
      "title": "Session title",
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z",
      "message_count": 10,
      "last_message": "Last message preview"
    }
  ]
}
```

### POST /api/sessions

Create a new chat session.

**Request Body:**
```json
{
  "user_id": "string (optional)",
  "title": "string (optional, default: 'New Chat')"
}
```

**Response (200):**
```json
{
  "session_id": "uuid"
}
```

### GET /api/sessions/{session_id}/messages

Get all messages in a session.

**Response (200):**
```json
{
  "messages": [
    {
      "id": "uuid",
      "session_id": "uuid",
      "role": "user|assistant",
      "content": "Message text",
      "model_used": "llama3.2:1b",
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

### DELETE /api/sessions/{session_id}

Delete (soft-delete) a chat session.

**Response (200):**
```json
{
  "status": "ok"
}
```

## AI Router Internal API

### POST /route

Route a message through the AI pipeline (internal only).

**Request Body:**
```json
{
  "message": "string",
  "session_id": "string",
  "history": [
    {"role": "user", "content": "..."},
    {"role": "assistant", "content": "..."}
  ]
}
```

**Response (200):**
```json
{
  "response": "AI response text",
  "model_used": "llama3.2:1b",
  "provider": "ollama",
  "tokens_used": 150,
  "intent": "question",
  "success": true
}
```
