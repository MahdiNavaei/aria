"""Circuit-breaker and bulkhead wrappers for dependency isolation."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from aria.core.resilience.circuit_breaker import CircuitBreaker, create_circuit_breaker


class CircuitOpenError(RuntimeError):
    """Raised when dependency circuit is open."""


class BulkheadRejectedError(RuntimeError):
    """Raised when bulkhead queue is saturated."""


@dataclass(frozen=True)
class BulkheadConfig:
    """Bulkhead concurrency/queue config."""

    max_concurrency: int
    max_queue: int


class Bulkhead:
    """Async bulkhead with bounded queue depth."""

    def __init__(self, config: BulkheadConfig) -> None:
        self.config = BulkheadConfig(
            max_concurrency=max(1, int(config.max_concurrency)),
            max_queue=max(0, int(config.max_queue)),
        )
        self._semaphore = asyncio.Semaphore(self.config.max_concurrency)
        self._waiting = 0
        self._lock = asyncio.Lock()

    async def acquire(self) -> bool:
        """Acquire one slot if queue bound allows waiting."""
        async with self._lock:
            if self._semaphore.locked() and self._waiting >= self.config.max_queue:
                return False
            self._waiting += 1
        await self._semaphore.acquire()
        async with self._lock:
            self._waiting = max(0, self._waiting - 1)
        return True

    def release(self) -> None:
        """Release one occupied slot."""
        self._semaphore.release()


class DependencyResilienceGuard:
    """Execute dependency calls with circuit + bulkhead protection."""

    DEFAULT_POOLS = {
        "browser_automation": BulkheadConfig(max_concurrency=3, max_queue=6),
        "os_automation": BulkheadConfig(max_concurrency=2, max_queue=4),
        "network_api": BulkheadConfig(max_concurrency=6, max_queue=12),
        "llm": BulkheadConfig(max_concurrency=4, max_queue=8),
        "vision_ocr": BulkheadConfig(max_concurrency=3, max_queue=6),
        "default": BulkheadConfig(max_concurrency=4, max_queue=8),
    }

    def __init__(self, pools: dict[str, BulkheadConfig] | None = None) -> None:
        selected = pools or self.DEFAULT_POOLS
        self._bulkheads = {name: Bulkhead(cfg) for name, cfg in selected.items()}
        self._breakers: dict[str, CircuitBreaker] = {}

    def _resolve_pool(self, pool: str) -> Bulkhead:
        return self._bulkheads.get(pool, self._bulkheads["default"])

    def breaker_for(self, dependency_name: str) -> CircuitBreaker:
        breaker = self._breakers.get(dependency_name)
        if breaker is None:
            breaker = create_circuit_breaker(dependency_name)
            self._breakers[dependency_name] = breaker
        return breaker

    async def run(
        self,
        *,
        pool: str,
        dependency_name: str,
        call: Callable[[], Awaitable[None] | Awaitable[object]],
    ) -> object | None:
        """Run dependency call under circuit + bulkhead safety."""
        breaker = self.breaker_for(dependency_name)
        if not breaker.allow_request():
            raise CircuitOpenError(f"circuit_open:{dependency_name}")

        bulkhead = self._resolve_pool(pool)
        acquired = await bulkhead.acquire()
        if not acquired:
            raise BulkheadRejectedError(f"bulkhead_saturated:{pool}")

        try:
            result = await call()
            breaker.record_success()
            return result
        except Exception:
            breaker.record_failure()
            raise
        finally:
            bulkhead.release()

