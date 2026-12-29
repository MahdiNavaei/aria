from __future__ import annotations

import time

import pytest

from aria.core.reliability.retry_policy import ErrorClass, RetryPolicyEngine


def test_retry_policy_classifies_transient_and_permanent() -> None:
    engine = RetryPolicyEngine.from_file()
    transient = engine.classify_error(TimeoutError("network timeout"))
    permanent = engine.classify_error(ValueError("schema validation failed"))
    assert transient is ErrorClass.TRANSIENT
    assert permanent is ErrorClass.PERMANENT


def test_retry_policy_backoff_is_capped_and_jittered(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = RetryPolicyEngine.from_file()
    profile = engine.profile_for("action_request")
    monkeypatch.setattr("aria.core.reliability.retry_policy.random.uniform", lambda lo, hi: hi)
    delay = engine.compute_delay(profile=profile, attempt=5)
    assert delay <= profile.max_delay_seconds * (1.0 + profile.jitter_ratio)


def test_retry_policy_stops_on_budget_and_attempt_limits() -> None:
    engine = RetryPolicyEngine.from_file()
    started = time.monotonic()
    decision_attempts = engine.decide(
        operation="run.step.start",
        exc=TimeoutError("timeout"),
        attempt=99,
        started_monotonic=started,
        run_retry_count=0,
    )
    assert decision_attempts.should_retry is False
    assert decision_attempts.reason == "max_attempts_exceeded"

    decision_budget = engine.decide(
        operation="run.step.start",
        exc=TimeoutError("timeout"),
        attempt=1,
        started_monotonic=started,
        run_retry_count=999,
    )
    assert decision_budget.should_retry is False
    assert decision_budget.reason == "run_retry_budget_exceeded"

