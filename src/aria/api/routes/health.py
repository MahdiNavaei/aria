"""Health endpoints for ARIA API."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from aria.core.resilience.checks import check_disk, check_kafka, check_memory, check_ollama, check_redis
from aria.core.resilience.health import HealthStatus

router = APIRouter()

_start_time = datetime.now(UTC)


def _uptime_seconds() -> float:
    return (datetime.now(UTC) - _start_time).total_seconds()


@router.get("/")
async def health() -> dict[str, str]:
    """Return basic health status."""
    return {"status": "ok"}


@router.get("/live")
async def liveness() -> dict[str, str]:
    """Kubernetes liveness probe — always 200 if process is running."""
    return {"status": "alive"}


@router.get("/ready")
async def readiness() -> JSONResponse:
    """Kubernetes readiness probe with component checks."""
    results = await _check_all()
    overall = HealthStatus.HEALTHY
    if any(r["status"] == HealthStatus.UNHEALTHY.value for r in results):
        overall = HealthStatus.UNHEALTHY
    elif any(r["status"] == HealthStatus.DEGRADED.value for r in results):
        overall = HealthStatus.DEGRADED

    payload: dict = {
        "status": overall.value,
        "uptime_seconds": round(_uptime_seconds(), 1),
        "checks": results,
    }
    if overall == HealthStatus.UNHEALTHY:
        return JSONResponse(payload, status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return JSONResponse(payload)


async def _check_all() -> list[dict[str, str | dict | None]]:
    checks = await asyncio.gather(
        check_redis(),
        check_kafka(),
        check_ollama(),
        check_memory(),
        check_disk(),
        return_exceptions=True,
    )
    results: list[dict[str, str | dict | None]] = []
    for item in checks:
        if isinstance(item, Exception):
            results.append({"component": "unknown", "status": HealthStatus.UNKNOWN.value, "error": str(item)})
            continue
        results.append(
            {
                "component": item.component_name,
                "status": item.status.value,
                "details": item.details,
                "error": item.error,
            },
        )
    return results
