# Database Schema

## PostgreSQL Database: `ai_chat`

### users

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK, DEFAULT uuid_generate_v4() | User identifier |
| username | VARCHAR(255) | NOT NULL, UNIQUE | Username |
| display_name | VARCHAR(255) | | Display name |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update time |
| is_active | BOOLEAN | DEFAULT TRUE | Active status |

### chat_sessions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK, DEFAULT uuid_generate_v4() | Session identifier |
| user_id | UUID | FK -> users(id), NOT NULL | Owner user |
| title | VARCHAR(500) | DEFAULT 'New Chat' | Session title |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update time |
| is_active | BOOLEAN | DEFAULT TRUE | Active status (soft delete) |

**Indexes:**
- `idx_chat_sessions_user_id` on `user_id`
- `idx_chat_sessions_updated_at` on `updated_at DESC`

### messages

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK, DEFAULT uuid_generate_v4() | Message identifier |
| session_id | UUID | FK -> chat_sessions(id), NOT NULL | Parent session |
| role | VARCHAR(20) | NOT NULL, CHECK (user/assistant/system) | Message role |
| content | TEXT | NOT NULL | Message content |
| model_used | VARCHAR(100) | | AI model used for response |
| tokens_used | INTEGER | DEFAULT 0 | Token count |
| response_time_ms | INTEGER | DEFAULT 0 | Response generation time |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation time |

**Indexes:**
- `idx_messages_session_id` on `session_id`
- `idx_messages_created_at` on `created_at`

### conversation_memory

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK, DEFAULT uuid_generate_v4() | Memory identifier |
| session_id | UUID | FK -> chat_sessions(id), NOT NULL | Parent session |
| summary | TEXT | | Conversation summary |
| key_topics | TEXT[] | | Array of key topics |
| message_count | INTEGER | DEFAULT 0 | Messages summarized |
| last_summarized_at | TIMESTAMPTZ | DEFAULT NOW() | Last summarization |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation time |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update |

**Indexes:**
- `idx_conversation_memory_session_id` on `session_id`

### model_usage_logs

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK, DEFAULT uuid_generate_v4() | Log identifier |
| session_id | UUID | FK -> chat_sessions(id), nullable | Related session |
| model_name | VARCHAR(100) | NOT NULL | Model name |
| provider | VARCHAR(50) | NOT NULL | Provider (ollama/deepseek/gemini) |
| prompt_tokens | INTEGER | DEFAULT 0 | Input tokens |
| completion_tokens | INTEGER | DEFAULT 0 | Output tokens |
| total_tokens | INTEGER | DEFAULT 0 | Total tokens |
| response_time_ms | INTEGER | DEFAULT 0 | Response time |
| success | BOOLEAN | DEFAULT TRUE | Success status |
| error_message | TEXT | | Error details if failed |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation time |

**Indexes:**
- `idx_model_usage_logs_model_name` on `model_name`
- `idx_model_usage_logs_created_at` on `created_at`

## Redis Data Structures

### DB 0 - Rate Limiting & API Cache
- `rate_limit:{ip}` — Sorted set for sliding window rate limiting

### DB 1 - Web Session Cache
- `web_session:{session_id}` — JSON string with cached session data (TTL: 1 hour)

### DB 2 - Worker Data
- `analytics:*` — Pending analytics entries for batch processing
