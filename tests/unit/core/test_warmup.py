"""Unit tests for warmup manager and API."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from aria.core.warmup import WarmUpManager, get_warmup_manager


def test_warmup_status_schema() -> None:
    """GET /api/warmup/status returns state, last_run_ts, checks, failures."""
    manager = WarmUpManager()
    status = manager.get_status()
    assert "state" in status
    assert "last_run_ts" in status
    assert "checks" in status
    assert "failures" in status
    assert "last_run_id" in status
    assert isinstance(status["state"], str)
    assert isinstance(status["checks"], list)
    assert isinstance(status["failures"], list)
    assert status["state"] in ("idle", "running", "completed", "completed_with_failures")


@pytest.mark.asyncio
async def test_warmup_run_triggers_checks() -> None:
    """Warmup run executes Redis, Kafka, Ollama, MCP, WebSocket checks (mocked)."""
    manager = WarmUpManager()
    manager.set_ws_ready(True)

    with (
        patch("aria.core.warmup.manager.check_redis", new_callable=AsyncMock) as mock_redis,
        patch("aria.core.warmup.manager.check_kafka", new_callable=AsyncMock) as mock_kafka,
        patch("aria.core.warmup.manager.check_ollama", new_callable=AsyncMock) as mock_ollama,
        patch("aria.core.mcp.client.get_mcp_client") as mock_mcp,
    ):
        from aria.core.resilience.health import HealthStatus
        from aria.core.resilience.health import HealthCheckResult
        from aria.core.resilience.health import ComponentType

        healthy = HealthCheckResult(
            component_name="x",
            component_type=ComponentType.SERVICE,
            status=HealthStatus.HEALTHY,
        )
        mock_redis.return_value = healthy
        mock_kafka.return_value = healthy
        mock_ollama.return_value = healthy
        mock_mcp.return_value.get_health_snapshot.return_value = {"status": "connected"}

        run_id = await manager.run()

        assert run_id
        mock_redis.assert_called_once()
        mock_kafka.assert_called_once()
        mock_ollama.assert_called_once_with(fast=True)
        mock_mcp.return_value.get_health_snapshot.assert_called_once()

        status = manager.get_status()
        assert status["state"] in ("completed", "completed_with_failures")
        assert len(status["checks"]) == 5
        names = {c["name"] for c in status["checks"]}
        assert names == {"redis", "kafka", "ollama", "mcp", "websocket"}
