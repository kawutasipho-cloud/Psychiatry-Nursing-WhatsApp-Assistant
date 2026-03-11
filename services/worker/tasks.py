"""Background worker tasks for conversation processing."""

import json
import logging
import os
import uuid

import asyncpg
import redis.asyncio as aioredis

logger = logging.getLogger(__name__)

# Configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "postgres")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "ai_chat")
POSTGRES_USER = os.getenv("POSTGRES_USER", "ai_chat_user")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")


def _get_redis_url() -> str:
    if REDIS_PASSWORD:
        return f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/2"
    return f"redis://{REDIS_HOST}:{REDIS_PORT}/2"


async def get_db_pool() -> asyncpg.Pool:
    """Create a database connection pool."""
    return await asyncpg.create_pool(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        database=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        min_size=1,
        max_size=3,
    )


async def get_redis_client() -> aioredis.Redis:
    """Create a Redis client."""
    return aioredis.from_url(_get_redis_url(), decode_responses=True)


async def summarize_conversations(pool: asyncpg.Pool) -> int:
    """Summarize long conversations for memory compression.

    Finds sessions with more than 20 messages that haven't been
    summarized recently, and creates/updates their summaries.
    """
    count = 0
    async with pool.acquire() as conn:
        # Find sessions needing summarization
        rows = await conn.fetch("""
            SELECT cs.id as session_id, COUNT(m.id) as msg_count
            FROM chat_sessions cs
            JOIN messages m ON m.session_id = cs.id
            WHERE cs.is_active = TRUE
            GROUP BY cs.id
            HAVING COUNT(m.id) > 20
            AND cs.id NOT IN (
                SELECT session_id FROM conversation_memory
                WHERE last_summarized_at > NOW() - INTERVAL '1 hour'
            )
            LIMIT 10
        """)

        for row in rows:
            session_id = row["session_id"]
            try:
                # Get recent messages for summary
                messages = await conn.fetch("""
                    SELECT role, content FROM messages
                    WHERE session_id = $1
                    ORDER BY created_at DESC
                    LIMIT 50
                """, session_id)

                # Create a simple summary (extract key topics)
                all_content = " ".join(m["content"][:200] for m in messages)
                words = all_content.lower().split()
                # Extract frequently used meaningful words as topics
                word_freq = {}
                stop_words = {"the", "a", "an", "is", "are", "was", "were", "be", "been",
                              "being", "have", "has", "had", "do", "does", "did", "will",
                              "would", "could", "should", "may", "might", "can", "i", "you",
                              "he", "she", "it", "we", "they", "me", "him", "her", "us",
                              "them", "my", "your", "his", "its", "our", "their", "this",
                              "that", "these", "those", "and", "or", "but", "in", "on", "at",
                              "to", "for", "of", "with", "by", "from", "not", "no", "so",
                              "if", "then", "than", "too", "very", "just", "about", "what",
                              "how", "when", "where", "who", "which", "why"}
                for word in words:
                    if len(word) > 3 and word not in stop_words:
                        word_freq[word] = word_freq.get(word, 0) + 1

                top_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
                key_topics = [t[0] for t in top_topics]

                summary = f"Conversation with {len(messages)} messages. Key topics: {', '.join(key_topics[:5])}"

                # Upsert conversation memory
                existing = await conn.fetchrow(
                    "SELECT id FROM conversation_memory WHERE session_id = $1",
                    session_id,
                )

                if existing:
                    await conn.execute("""
                        UPDATE conversation_memory
                        SET summary = $1, key_topics = $2, message_count = $3,
                            last_summarized_at = NOW(), updated_at = NOW()
                        WHERE session_id = $4
                    """, summary, key_topics, len(messages), session_id)
                else:
                    await conn.execute("""
                        INSERT INTO conversation_memory (id, session_id, summary, key_topics, message_count)
                        VALUES ($1, $2, $3, $4, $5)
                    """, uuid.uuid4(), session_id, summary, key_topics, len(messages))

                count += 1
                logger.info(f"Summarized session {session_id}")

            except Exception as e:
                logger.error(f"Error summarizing session {session_id}: {e}")

    return count


async def log_model_usage_analytics(pool: asyncpg.Pool, redis_client: aioredis.Redis) -> int:
    """Process and log model usage analytics from Redis."""
    count = 0
    try:
        # Check for pending analytics entries in Redis
        keys = []
        async for key in redis_client.scan_iter("analytics:*", count=100):
            keys.append(key)

        for key in keys[:50]:
            try:
                data_str = await redis_client.get(key)
                if not data_str:
                    continue

                data = json.loads(data_str)

                async with pool.acquire() as conn:
                    session_id = data.get("session_id")
                    session_uuid = uuid.UUID(session_id) if session_id else None

                    await conn.execute("""
                        INSERT INTO model_usage_logs
                            (id, session_id, model_name, provider, prompt_tokens,
                             completion_tokens, total_tokens, response_time_ms, success, error_message)
                        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
                    """,
                        uuid.uuid4(),
                        session_uuid,
                        data.get("model_name", "unknown"),
                        data.get("provider", "unknown"),
                        data.get("prompt_tokens", 0),
                        data.get("completion_tokens", 0),
                        data.get("total_tokens", 0),
                        data.get("response_time_ms", 0),
                        data.get("success", True),
                        data.get("error_message"),
                    )

                await redis_client.delete(key)
                count += 1

            except Exception as e:
                logger.error(f"Error processing analytics key {key}: {e}")

    except Exception as e:
        logger.error(f"Error in analytics logging: {e}")

    return count


async def cleanup_old_data(pool: asyncpg.Pool) -> None:
    """Clean up old data from the database."""
    try:
        async with pool.acquire() as conn:
            # Delete model usage logs older than 30 days
            result = await conn.execute(
                "DELETE FROM model_usage_logs WHERE created_at < NOW() - INTERVAL '30 days'"
            )
            logger.info(f"Cleaned up old model usage logs: {result}")

            # Delete inactive sessions older than 90 days
            result = await conn.execute("""
                DELETE FROM chat_sessions
                WHERE is_active = FALSE AND updated_at < NOW() - INTERVAL '90 days'
            """)
            logger.info(f"Cleaned up old inactive sessions: {result}")

    except Exception as e:
        logger.error(f"Error in cleanup: {e}")
