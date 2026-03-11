"""Rate limiting service using Redis."""

import logging
import time

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get or create the Redis client."""
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            settings.redis_url,
            decode_responses=True,
        )
    return _redis_client


async def close_redis() -> None:
    """Close the Redis client."""
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None


async def check_rate_limit(client_ip: str) -> bool:
    """Check if a client has exceeded the rate limit. Returns True if allowed."""
    try:
        client = await get_redis()
        key = f"rate_limit:{client_ip}"
        current_time = int(time.time())
        window_start = current_time - settings.rate_limit_window

        pipe = client.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zadd(key, {str(current_time): current_time})
        pipe.zcard(key)
        pipe.expire(key, settings.rate_limit_window)
        results = await pipe.execute()

        request_count = results[2]
        return request_count <= settings.rate_limit_requests
    except Exception as e:
        logger.error(f"Rate limit check failed: {e}")
        return True  # Allow request if Redis is down


async def check_redis() -> bool:
    """Check if Redis is accessible."""
    try:
        client = await get_redis()
        await client.ping()
        return True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False
