"""Worker scheduler — runs background tasks on intervals."""

import asyncio
import logging
import os
import signal
import sys

from tasks import (
    cleanup_old_data,
    get_db_pool,
    get_redis_client,
    log_model_usage_analytics,
    summarize_conversations,
)

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Task intervals (seconds)
SUMMARIZE_INTERVAL = 300     # 5 minutes
ANALYTICS_INTERVAL = 60      # 1 minute
CLEANUP_INTERVAL = 3600      # 1 hour

running = True


def shutdown_handler(signum, frame):
    """Handle shutdown signals."""
    global running
    logger.info("Shutdown signal received, stopping worker...")
    running = False


async def run_periodic_task(name: str, task_func, interval: int, *args):
    """Run a task periodically."""
    while running:
        try:
            logger.debug(f"Running task: {name}")
            result = await task_func(*args)
            if result is not None:
                logger.info(f"Task {name} completed: {result}")
        except Exception as e:
            logger.error(f"Task {name} failed: {e}")

        # Wait in small increments so we can check running flag
        for _ in range(interval):
            if not running:
                break
            await asyncio.sleep(1)


async def main():
    """Main worker loop."""
    logger.info("Starting worker service...")

    # Wait for dependencies to be ready
    pool = None
    redis_client = None
    retries = 0
    max_retries = 30

    while retries < max_retries:
        try:
            pool = await get_db_pool()
            redis_client = await get_redis_client()
            await redis_client.ping()
            logger.info("Connected to database and Redis")
            break
        except Exception as e:
            retries += 1
            logger.warning(f"Waiting for dependencies (attempt {retries}/{max_retries}): {e}")
            await asyncio.sleep(5)

    if pool is None or redis_client is None:
        logger.error("Failed to connect to dependencies after maximum retries")
        sys.exit(1)

    logger.info("Worker service started successfully")

    # Run tasks concurrently
    tasks = [
        asyncio.create_task(
            run_periodic_task("summarize", summarize_conversations, SUMMARIZE_INTERVAL, pool)
        ),
        asyncio.create_task(
            run_periodic_task("analytics", log_model_usage_analytics, ANALYTICS_INTERVAL, pool, redis_client)
        ),
        asyncio.create_task(
            run_periodic_task("cleanup", cleanup_old_data, CLEANUP_INTERVAL, pool)
        ),
    ]

    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        logger.info("Tasks cancelled")
    finally:
        if pool:
            await pool.close()
        if redis_client:
            await redis_client.close()
        logger.info("Worker service stopped")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, shutdown_handler)
    signal.signal(signal.SIGINT, shutdown_handler)
    asyncio.run(main())
