"""Warm-up manager for ARIA backend readiness."""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from aria.core.resilience.checks import check_kafka, check_ollama, check_redis
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class WarmUpManager:
    """Runs readiness checks: Redis, Kafka, Ollama, MCP, WebSocket marker."""

    def __init__(self) -> None:
        self._state: str = "idle"
        self._last_run_ts: float | None = None
        self._last_checks: list[dict[str, Any]] = []
        self._last_failures: list[str] = []
        self._last_run_id: str | None = None
        self._ws_ready: bool = True

    @property
    def state(self) -> str:
        return self._state

    def set_ws_ready(self, ready: bool) -> None:
        """Mark WebSocket server as ready."""
        self._ws_ready = ready

    def start_run(self) -> str:
        """Start a warmup run; returns run_id immediately. Call run_impl(run_id) to execute."""
        return str(uuid4())

    async def run(self, run_id: str | None = None) -> str:
        """Run warmup checks asynchronously. Returns run_id."""
        if run_id is None:
            run_id = str(uuid4())
        self._state = "running"
        self._last_run_id = run_id
        start = time.perf_counter()
        checks: list[dict[str, Any]] = []
        failures: list[str] = []

        # A) Redis ping
        try:
            result = await check_redis()
            ok = result.status.value == "healthy"
            checks.append({"name": "redis", "ok": ok, "detail": result.error or "ok"})
            if not ok:
                failures.append(f"redis:{result.error or 'unknown'}")
        except Exception as exc:  # noqa: BLE001
            checks.append({"name": "redis", "ok": False, "detail": str(exc)})
            failures.append(f"redis:{exc}")

        # B) Kafka connectivity (dry-run: just check connectivity)
        try:
            result = await check_kafka()
            ok = result.status.value == "healthy"
            checks.append({"name": "kafka", "ok": ok, "detail": result.error or "ok"})
            if not ok:
                failures.append(f"kafka:{result.error or 'unknown'}")
        except Exception as exc:  # noqa: BLE001
            checks.append({"name": "kafka", "ok": False, "detail": str(exc)})
            failures.append(f"kafka:{exc}")

        # C) Ollama: 1 tiny chat request
        try:
            result = await check_ollama(fast=True)
            ok = result.status.value in ("healthy", "degraded")
            checks.append({"name": "ollama", "ok": ok, "detail": result.error or "ok"})
            if not ok:
                failures.append(f"ollama:{result.error or 'unknown'}")
        except Exception as exc:  # noqa: BLE001
            checks.append({"name": "ollama", "ok": False, "detail": str(exc)})
            failures.append(f"ollama:{exc}")

        # D) MCP: /api/mcp/status probe (no navigation)
        try:
            from aria.core.mcp.client import get_mcp_client

            client = get_mcp_client()
            snapshot = client.get_health_snapshot()
            status = str(snapshot.get("status", "unknown"))
            ok = status == "connected"
            checks.append({"name": "mcp", "ok": ok, "detail": status})
            if not ok:
                failures.append(f"mcp:{status}")
        except Exception as exc:  # noqa: BLE001
            checks.append({"name": "mcp", "ok": False, "detail": str(exc)})
            failures.append(f"mcp:{exc}")

        # E) WebSocket readiness marker
        checks.append({"name": "websocket", "ok": self._ws_ready, "detail": "ready" if self._ws_ready else "not_ready"})
        if not self._ws_ready:
            failures.append("websocket:not_ready")

        duration_ms = (time.perf_counter() - start) * 1000
        self._last_checks = checks
        self._last_failures = failures
        self._last_run_ts = time.time()
        self._state = "completed" if not failures else "completed_with_failures"

        try:
            from aria.observability.prometheus import PROMETHEUS_AVAILABLE

            if PROMETHEUS_AVAILABLE:
                from aria.observability.prometheus import WARMUP_RUNS_TOTAL, WARMUP_FAILURES_TOTAL, WARMUP_DURATION_MS

                WARMUP_RUNS_TOTAL.inc()
                WARMUP_FAILURES_TOTAL.inc(len(failures))
                WARMUP_DURATION_MS.observe(duration_ms)
        except Exception:  # noqa: BLE001
            pass

        logger.info(
            "Warmup completed",
            run_id=run_id,
            duration_ms=round(duration_ms, 1),
            failures=len(failures),
            checks=[c["name"] for c in checks],
        )
        return run_id

    def get_status(self) -> dict[str, Any]:
        """Return current warmup status."""
        return {
            "state": self._state,
            "last_run_ts": datetime.fromtimestamp(self._last_run_ts, tz=timezone.utc).isoformat() if self._last_run_ts else None,
            "last_run_id": self._last_run_id,
            "checks": self._last_checks,
            "failures": self._last_failures,
        }


_manager: WarmUpManager | None = None


def get_warmup_manager() -> WarmUpManager:
    """Return singleton WarmUpManager."""
    global _manager  # noqa: PLW0603
    if _manager is None:
        _manager = WarmUpManager()
    return _manager
