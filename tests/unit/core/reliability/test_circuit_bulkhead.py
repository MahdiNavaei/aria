from __future__ import annotations

import asyncio

import pytest

from aria.core.reliability.circuit_bulkhead import (
    BulkheadConfig,
    BulkheadRejectedError,
    CircuitOpenError,
    DependencyResilienceGuard,
)
from aria.core.resilience.circuit_breaker import _breakers


@pytest.mark.asyncio
async def test_bulkhead_rejects_when_queue_saturated() -> None:
    guard = DependencyResilienceGuard(
        pools={"default": BulkheadConfig(max_concurrency=1, max_queue=0)},
    )

    async def _slow() -> None:
        await asyncio.sleep(0.2)

    first = asyncio.create_task(guard.run(pool="default", dependency_name="dep.bulkhead", call=_slow))
    await asyncio.sleep(0.05)
    with pytest.raises(BulkheadRejectedError):
        await guard.run(pool="default", dependency_name="dep.bulkhead", call=_slow)
    await first


@pytest.mark.asyncio
async def test_circuit_open_fails_fast() -> None:
    _breakers.clear()
    guard = DependencyResilienceGuard()
    dependency = "dep.circuit"

    async def _fail() -> None:
        raise RuntimeError("down")

    for _ in range(5):
        with pytest.raises(RuntimeError):
            await guard.run(pool="default", dependency_name=dependency, call=_fail)

    with pytest.raises(CircuitOpenError):
        await guard.run(pool="default", dependency_name=dependency, call=_fail)


@pytest.mark.asyncio
async def test_breaker_state_isolated_per_guard_instance() -> None:
    _breakers.clear()
    dependency = "dep.isolated"
    failing_guard = DependencyResilienceGuard()
    healthy_guard = DependencyResilienceGuard()

    async def _fail() -> None:
        raise RuntimeError("down")

    async def _ok() -> None:
        return None

    for _ in range(5):
        with pytest.raises(RuntimeError):
            await failing_guard.run(pool="default", dependency_name=dependency, call=_fail)

    with pytest.raises(CircuitOpenError):
        await failing_guard.run(pool="default", dependency_name=dependency, call=_fail)

    await healthy_guard.run(pool="default", dependency_name=dependency, call=_ok)

