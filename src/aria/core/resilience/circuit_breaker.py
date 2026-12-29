"""Circuit breaker pattern for resilience."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from threading import Lock
from typing import Any, Callable, TypeVar

from aria.core.resilience import get_resilience_config
from aria.utils.logging import get_logger

logger = get_logger(__name__)

T = TypeVar("T")


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration."""

    failure_threshold: int = 5
    success_threshold: int = 2
    recovery_timeout_seconds: int = 30


class CircuitBreaker:
    """Circuit breaker with failure/success tracking."""

    def __init__(self, name: str, config: CircuitBreakerConfig | None = None) -> None:
        self.name = name
        self._config = config or CircuitBreakerConfig()
        self._lock = Lock()
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._successes = 0
        self._opened_at: float | None = None

    def allow_request(self) -> bool:
        """Return True if request is allowed."""
        with self._lock:
            if self._state == CircuitState.CLOSED:
                return True
            if self._state == CircuitState.OPEN:
                if self._opened_at is None:
                    return False
                if time.time() - self._opened_at >= self._config.recovery_timeout_seconds:
                    self._state = CircuitState.HALF_OPEN
                    self._successes = 0
                    return True
                return False
            return True

    def record_success(self) -> None:
        with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._successes += 1
                if self._successes >= self._config.success_threshold:
                    self._state = CircuitState.CLOSED
                    self._failures = 0
                    self._successes = 0
                    self._opened_at = None
                    logger.info("Circuit closed", name=self.name)
            else:
                self._failures = 0

    def record_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._failures >= self._config.failure_threshold:
                self._state = CircuitState.OPEN
                self._opened_at = time.time()
                logger.warning("Circuit opened", name=self.name)

    def call(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Execute function with circuit breaker protection."""
        if not self.allow_request():
            raise RuntimeError(f"Circuit breaker open for {self.name}")
        try:
            result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception:
            self.record_failure()
            raise


_breakers: dict[str, CircuitBreaker] = {}


def create_circuit_breaker(name: str) -> CircuitBreaker:
    """Create a fresh circuit breaker using configured defaults for the dependency."""
    return CircuitBreaker(name, _load_config(name))


def get_circuit_breaker(name: str) -> CircuitBreaker:
    """Get circuit breaker by name."""
    if name in _breakers:
        return _breakers[name]

    breaker = create_circuit_breaker(name)
    _breakers[name] = breaker
    return breaker


def _load_config(name: str) -> CircuitBreakerConfig:
    data = get_resilience_config().get("resilience", {}).get("circuit_breakers", {})
    config_data = data.get(name, {})
    return CircuitBreakerConfig(
        failure_threshold=int(config_data.get("failure_threshold", 5)),
        success_threshold=int(config_data.get("success_threshold", 2)),
        recovery_timeout_seconds=int(config_data.get("recovery_timeout_seconds", 30)),
    )
