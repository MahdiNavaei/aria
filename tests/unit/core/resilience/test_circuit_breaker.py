from __future__ import annotations

from aria.core.resilience.circuit_breaker import CircuitBreaker, CircuitBreakerConfig, CircuitState


def test_circuit_breaker_half_open_recovers_after_cooldown(monkeypatch) -> None:  # noqa: ANN001
    now = {"value": 1_000.0}

    monkeypatch.setattr(
        "aria.core.resilience.circuit_breaker.time.time",
        lambda: now["value"],
    )

    breaker = CircuitBreaker(
        "ollama:http://localhost:11434",
        CircuitBreakerConfig(failure_threshold=1, success_threshold=1, recovery_timeout_seconds=5),
    )

    assert breaker.allow_request() is True
    breaker.record_failure()
    assert breaker.allow_request() is False

    now["value"] += 6
    assert breaker.allow_request() is True
    assert breaker._state == CircuitState.HALF_OPEN

    breaker.record_success()
    assert breaker._state == CircuitState.CLOSED
    assert breaker.allow_request() is True
