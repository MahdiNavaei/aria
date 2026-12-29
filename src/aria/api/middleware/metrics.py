"""Prometheus HTTP metrics middleware for ARIA API.

Automatically tracks per-request metrics:
- http_request_duration_seconds (Histogram)
- http_requests_total (Counter by method, path, status)

R&D Note: If prometheus-fastapi-instrumentator is installed,
it can replace this middleware entirely with:
    from prometheus_fastapi_instrumentator import Instrumentator
    Instrumentator().instrument(app).expose(app)
Install: pip install prometheus-fastapi-instrumentator
"""

from __future__ import annotations

import time
from typing import Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from aria.utils.logging import get_logger

logger = get_logger(__name__)

# Try to use prometheus_client; gracefully degrade if not installed
try:
    from prometheus_client import Counter, Histogram

    REQUEST_DURATION = Histogram(
        "http_request_duration_seconds",
        "HTTP request duration in seconds",
        ["method", "path", "status_code"],
        buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
    )

    REQUEST_COUNT = Counter(
        "http_requests_total",
        "Total HTTP requests",
        ["method", "path", "status_code"],
    )

    _METRICS_AVAILABLE = True
except ImportError:
    _METRICS_AVAILABLE = False
    logger.debug("prometheus_client not available, metrics middleware disabled")


def _normalize_path(path: str) -> str:
    """Normalize URL path for metric labels.

    Replaces dynamic path segments (UUIDs, numbers) with placeholders
    to avoid high-cardinality label explosion.
    """
    import re  # noqa: PLC0415

    # Replace UUIDs
    path = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "{id}", path)
    # Replace numeric IDs
    path = re.sub(r"/\d+(/|$)", "/{id}\\1", path)
    return path


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware that records Prometheus HTTP metrics per request."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Record request duration and count."""
        if not _METRICS_AVAILABLE:
            return await call_next(request)

        # Skip metrics endpoint itself to avoid self-referential recording
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        path = _normalize_path(request.url.path)
        start = time.perf_counter()

        try:
            response = await call_next(request)
            status = str(response.status_code)
        except Exception:
            status = "500"
            raise
        finally:
            duration = time.perf_counter() - start
            REQUEST_DURATION.labels(method=method, path=path, status_code=status).observe(duration)
            REQUEST_COUNT.labels(method=method, path=path, status_code=status).inc()

        return response
