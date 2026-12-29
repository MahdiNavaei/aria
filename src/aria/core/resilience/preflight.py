"""Strict infrastructure preflight for Brain runs.

This module enforces the "infrastructure-aware + self-healing" mandate:
- Redis (state store)
- Kafka/Redpanda (event bus)
- Qdrant (vector store)

If any are unhealthy, attempt docker-compose auto-start and re-check with
exponential backoff. If still unhealthy, fail fast with diagnostics.
"""

from __future__ import annotations

import asyncio
from typing import Any

from aria.core.resilience.checks import check_kafka, check_qdrant, check_redis
from aria.core.resilience.health import HealthStatus
from aria.core.resilience.infra_autostart import ensure_infra_services
from aria.utils.logging import get_logger

logger = get_logger(__name__)


async def ensure_infrastructure_ready(
    *,
    max_attempts: int = 5,
    backoff_seconds: list[int] | None = None,
) -> dict[str, Any]:
    """Ensure required infra is healthy, optionally auto-starting via Docker Compose.

    Returns a diagnostic dict:
      {"ok": bool, "attempts": int, "checks": {name: {...}}, "unhealthy": [...]}
    """
    if backoff_seconds is None:
        backoff_seconds = [5, 10, 20, 40, 80]

    checks_by_name: dict[str, Any] = {}
    unhealthy: list[str] = []

    attempts = 0
    while attempts < max_attempts:
        attempts += 1
        kafka, redis, qdrant = await asyncio.gather(
            check_kafka(),
            check_redis(),
            check_qdrant(),
        )
        results = [kafka, redis, qdrant]
        checks_by_name = {
            item.component_name: item.model_dump(mode="json") for item in results
        }

        unhealthy = [
            item.component_name
            for item in results
            if item.status != HealthStatus.HEALTHY
        ]
        if not unhealthy:
            return {
                "ok": True,
                "attempts": attempts,
                "checks": checks_by_name,
                "unhealthy": [],
            }

        if attempts >= max_attempts:
            break

        # Attempt docker auto-start for just the unhealthy components.
        service_names = [
            "kafka" if name == "kafka" else name
            for name in unhealthy
        ]
        try:
            await ensure_infra_services(service_names, wait_timeout_seconds=40)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Infrastructure auto-start attempt failed", error=str(exc), services=service_names)

        delay = backoff_seconds[min(attempts - 1, len(backoff_seconds) - 1)]
        await asyncio.sleep(max(0, int(delay)))

    return {
        "ok": False,
        "attempts": attempts,
        "checks": checks_by_name,
        "unhealthy": unhealthy,
    }

