from __future__ import annotations

import pytest

import aria.core.reliability.dlq_router as dlq_module
from aria.adapters.redis.state_store import InMemoryStateStore
from aria.core.reliability.dlq_router import RunQuarantineManager, build_dlq_event
from aria.models.events import EventEnvelope, EventType


def test_build_dlq_event_contains_original_event_and_history() -> None:
    source = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-1",
        trace_id="trace-1",
        run_id="run-1",
        step_id="step-1",
        payload={"capability_id": "web.click"},
    )
    dlq_event = build_dlq_event(
        original_event=source,
        exc=RuntimeError("boom"),
        failure_class="TRANSIENT_DEP",
        reason_code="downstream_error",
        attempts=3,
        retry_history=[{"attempt": 1, "retry": True}],
        handler_version="tests",
        build_id="build-test",
        consumer_group="cg-test",
        partition=2,
        offset=120,
    )
    assert dlq_event.payload["original_event"]["event_id"] == source.event_id
    assert dlq_event.payload["failure"]["failure_class"] == "TRANSIENT_DEP"
    assert dlq_event.payload["failure"]["reason_code"] == "downstream_error"
    assert dlq_event.payload["failure"]["error_fingerprint"]
    assert dlq_event.metadata["dlq_attempts"] == 3
    assert dlq_event.metadata["dlq_reason_code"] == "downstream_error"
    assert dlq_event.metadata["dlq_fingerprint"]
    assert dlq_event.metadata["dlq_payload_digest"]


def test_dlq_fingerprint_uses_normalized_payload_digest() -> None:
    source_a = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-a",
        trace_id="trace-a",
        run_id="run-a",
        step_id="step-a",
        payload={"capability_id": "web.click", "action_id": "dynamic-a", "request_id": "req-a"},
    )
    source_b = EventEnvelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-b",
        trace_id="trace-b",
        run_id="run-b",
        step_id="step-b",
        payload={"capability_id": "web.click", "action_id": "dynamic-b", "request_id": "req-b"},
    )
    dlq_a = build_dlq_event(
        original_event=source_a,
        exc=TimeoutError("dependency timeout"),
        failure_class="TIMEOUT",
        reason_code="timeout",
        attempts=1,
        retry_history=[],
        handler_version="tests",
        build_id="build-a",
        consumer_group="cg-a",
        partition=0,
        offset=1,
    )
    dlq_b = build_dlq_event(
        original_event=source_b,
        exc=TimeoutError("dependency timeout"),
        failure_class="TIMEOUT",
        reason_code="timeout",
        attempts=1,
        retry_history=[],
        handler_version="tests",
        build_id="build-a",
        consumer_group="cg-a",
        partition=0,
        offset=1,
    )
    assert dlq_a.payload["failure"]["payload_digest"] == dlq_b.payload["failure"]["payload_digest"]
    assert dlq_a.payload["failure"]["error_fingerprint"] == dlq_b.payload["failure"]["error_fingerprint"]


@pytest.mark.asyncio
async def test_quarantine_manager_marks_run_after_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    store = InMemoryStateStore()

    async def _store() -> InMemoryStateStore:
        return store

    monkeypatch.setattr(dlq_module, "get_state_store", _store)
    manager = RunQuarantineManager(failure_threshold=2, ttl_seconds=300)
    first = await manager.record_failure("run-1", reason="transient_retry_exhausted")
    second = await manager.record_failure("run-1", reason="transient_retry_exhausted")
    assert first.quarantined is False
    assert second.quarantined is True
    assert await manager.is_quarantined("run-1") is True
