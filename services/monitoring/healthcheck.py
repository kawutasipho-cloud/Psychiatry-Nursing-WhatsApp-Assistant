"""Health check monitoring service.

Periodically checks the health of all services and logs their status.
"""

import asyncio
import logging
import signal

import httpx

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Service endpoints to check
SERVICES = {
    "webhook-api": "http://webhook-api:8000/health",
    "ai-router": "http://ai-router:8000/health",
    "web-portal": "http://web-portal:8000/health",
    "nginx": "http://nginx:80/nginx-health",
}

CHECK_INTERVAL = 60  # seconds
running = True


def shutdown_handler(signum, frame):
    global running
    logger.info("Shutdown signal received")
    running = False


async def check_service(name: str, url: str) -> dict:
    """Check a single service health endpoint."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            return {
                "service": name,
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "status_code": response.status_code,
                "details": response.json() if response.status_code == 200 else None,
            }
    except httpx.ConnectError:
        return {"service": name, "status": "unreachable", "status_code": 0, "details": None}
    except Exception as e:
        return {"service": name, "status": "error", "status_code": 0, "details": str(e)}


async def run_health_checks():
    """Run health checks for all services."""
    results = await asyncio.gather(
        *[check_service(name, url) for name, url in SERVICES.items()]
    )

    healthy_count = sum(1 for r in results if r["status"] == "healthy")
    total = len(results)

    logger.info(f"Health check: {healthy_count}/{total} services healthy")

    for result in results:
        status = result["status"]
        name = result["service"]
        if status == "healthy":
            logger.info(f"  [{name}] OK")
        else:
            logger.warning(f"  [{name}] {status.upper()}")

    return results


async def main():
    """Main monitoring loop."""
    logger.info("Starting health check monitoring service...")

    # Initial delay to let services start
    await asyncio.sleep(30)

    while running:
        try:
            await run_health_checks()
        except Exception as e:
            logger.error(f"Health check error: {e}")

        for _ in range(CHECK_INTERVAL):
            if not running:
                break
            await asyncio.sleep(1)

    logger.info("Monitoring service stopped")


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, shutdown_handler)
    signal.signal(signal.SIGINT, shutdown_handler)
    asyncio.run(main())
