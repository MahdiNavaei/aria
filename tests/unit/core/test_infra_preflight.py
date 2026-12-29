import asyncio

import pytest

from aria.core.resilience.health import ComponentType, HealthCheckResult, HealthStatus


def _hc(name: str, status: HealthStatus) -> HealthCheckResult:
    return HealthCheckResult(
        component_name=name,
        component_type=ComponentType.SERVICE,
        status=status,
        latency_ms=1.0,
    )


@pytest.mark.asyncio
async def test_infra_preflight_autostarts_and_backs_off(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.core.resilience import preflight as mod

    calls: list[list[str]] = []
    sleeps: list[int] = []

    lock = asyncio.Lock()
    state = {"attempt": 0, "calls": 0}

    async def _fake_check(name: str) -> HealthCheckResult:
        async with lock:
            idx = state["attempt"]
            state["calls"] += 1
            if state["calls"] % 3 == 0:
                state["attempt"] += 1
        if idx == 0:
            if name in {"kafka", "qdrant"}:
                return _hc(name, HealthStatus.UNHEALTHY)
            return _hc(name, HealthStatus.HEALTHY)
        return _hc(name, HealthStatus.HEALTHY)

    async def fake_check_kafka() -> HealthCheckResult:
        return await _fake_check("kafka")

    async def fake_check_redis() -> HealthCheckResult:
        return await _fake_check("redis")

    async def fake_check_qdrant() -> HealthCheckResult:
        return await _fake_check("qdrant")

    async def fake_ensure(services: list[str], wait_timeout_seconds: int = 40) -> None:
        _ = wait_timeout_seconds
        calls.append(list(services))

    async def fake_sleep(seconds: int) -> None:
        sleeps.append(int(seconds))

    monkeypatch.setattr(mod, "check_kafka", fake_check_kafka)
    monkeypatch.setattr(mod, "check_redis", fake_check_redis)
    monkeypatch.setattr(mod, "check_qdrant", fake_check_qdrant)
    monkeypatch.setattr(mod, "ensure_infra_services", fake_ensure)
    monkeypatch.setattr(mod.asyncio, "sleep", fake_sleep)

    result = await mod.ensure_infrastructure_ready(max_attempts=5, backoff_seconds=[5, 10, 20, 40, 80])

    assert result["ok"] is True
    assert result["attempts"] == 2
    assert calls == [["kafka", "qdrant"]]
    assert sleeps == [5]


@pytest.mark.asyncio
async def test_infra_preflight_caps_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.core.resilience import preflight as mod

    async def fake_check_kafka() -> HealthCheckResult:
        return _hc("kafka", HealthStatus.UNHEALTHY)

    async def fake_check_redis() -> HealthCheckResult:
        return _hc("redis", HealthStatus.UNHEALTHY)

    async def fake_check_qdrant() -> HealthCheckResult:
        return _hc("qdrant", HealthStatus.UNHEALTHY)

    async def fake_ensure(services: list[str], wait_timeout_seconds: int = 40) -> None:
        _ = services
        _ = wait_timeout_seconds

    async def fake_sleep(seconds: int) -> None:
        _ = seconds

    monkeypatch.setattr(mod, "check_kafka", fake_check_kafka)
    monkeypatch.setattr(mod, "check_redis", fake_check_redis)
    monkeypatch.setattr(mod, "check_qdrant", fake_check_qdrant)
    monkeypatch.setattr(mod, "ensure_infra_services", fake_ensure)
    monkeypatch.setattr(mod.asyncio, "sleep", fake_sleep)

    result = await mod.ensure_infrastructure_ready(max_attempts=3, backoff_seconds=[1, 2, 3])

    assert result["ok"] is False
    assert result["attempts"] == 3
    assert set(result["unhealthy"]) == {"kafka", "redis", "qdrant"}

