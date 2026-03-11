"""Session management using Redis for caching."""

import json
import logging
import os

import redis.asyncio as aioredis

logger = logging.getLogger(__name__)

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", "")

_redis_client: aioredis.Redis | None = None


def _get_redis_url() -> str:
    if REDIS_PASSWORD:
        return f"redis://:{REDIS_PASSWORD}@{REDIS_HOST}:{REDIS_PORT}/1"
    return f"redis://{REDIS_HOST}:{REDIS_PORT}/1"


async def get_redis() -> aioredis.Redis:
    """Get or create the Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            _get_redis_url(),
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """Close Redis connection."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None


async def cache_session_data(session_id: str, data: dict, ttl: int = 3600) -> None:
    """Cache session data in Redis."""
    try:
        client = await get_redis()
        await client.setex(
            f"web_session:{session_id}",
            ttl,
            json.dumps(data),
        )
    except Exception as e:
        logger.error(f"Error caching session data: {e}")


async def get_cached_session(session_id: str) -> dict | None:
    """Get cached session data from Redis."""
    try:
        client = await get_redis()
        data = await client.get(f"web_session:{session_id}")
        if data:
            return json.loads(data)
        return None
    except Exception as e:
        logger.error(f"Error getting cached session: {e}")
        return None


async def invalidate_session_cache(session_id: str) -> None:
    """Invalidate cached session data."""
    try:
        client = await get_redis()
        await client.delete(f"web_session:{session_id}")
    except Exception as e:
        logger.error(f"Error invalidating session cache: {e}")
