from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

import aria.core.learning.lessons as lessons
from aria.models.events import EventEnvelope, EventType


class _FakeStateStore:
    def __init__(self) -> None:
        self._sessions: dict[str, dict] = {}
        self._cache: dict[str, object] = {}

    async def set_session_state(self, session_id: str, payload: dict) -> None:
        self._sessions[session_id] = dict(payload)

    async def get_session_state(self, session_id: str) -> dict | None:
        state = self._sessions.get(session_id)
        return dict(state) if isinstance(state, dict) else None

    async def cache_get(self, key: str) -> object:
        return self._cache.get(key)

    async def cache_set(self, key: str, value: object, ttl: int | None = None) -> None:
        _ = ttl
        self._cache[key] = value


def _monotonic_from(values: list[float]) -> callable:
    iterator = iter(values)
    fallback = values[-1] if values else 0.0

    def _next() -> float:
        nonlocal fallback
        try:
            fallback = next(iterator)
        except StopIteration:
            fallback += 0.1
        return fallback

    return _next


@pytest.mark.asyncio
async def test_verify_learning_pipeline_retries_kafka_probe_and_succeeds(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    store = _FakeStateStore()
    emitted: list[tuple[EventType, dict[str, object]]] = []

    async def _get_state_store() -> _FakeStateStore:
        return store

    class _Emitter:
        @staticmethod
        async def emit(event_type: EventType, payload: dict[str, object]) -> None:
            emitted.append((event_type, dict(payload)))

    class _Consumer:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            _ = args, kwargs
            self._calls = 0

        async def start(self) -> None:
            return None

        async def stop(self) -> None:
            return None

        async def getmany(self, timeout_ms: int, max_records: int) -> dict[tuple[str, int], list[SimpleNamespace]]:
            _ = timeout_ms, max_records
            self._calls += 1
            if self._calls != 2 or not emitted:
                return {}

            payload = dict(emitted[-1][1])
            event = EventEnvelope(
                event_type=EventType.LEARNING_ARTIFACT,
                session_id=str(payload.get("session_id") or ""),
                trace_id=str(payload.get("trace_id") or ""),
                payload=payload,
            )
            return {("learning_artifact", 0): [SimpleNamespace(value=event)]}

    async def _upsert_run_embedding(**kwargs) -> str:  # noqa: ANN003
        _ = kwargs
        return "point-1"

    async def _count_embeddings_for_trace(**kwargs) -> int:  # noqa: ANN003
        _ = kwargs
        return 1

    import aiokafka  # noqa: PLC0415

    monkeypatch.setattr(lessons, "StateStore", _FakeStateStore)
    monkeypatch.setattr(lessons, "get_state_store", _get_state_store)
    monkeypatch.setattr(lessons, "EventEmitter", _Emitter)
    monkeypatch.setattr(lessons, "get_settings", lambda: SimpleNamespace(kafka=SimpleNamespace(bootstrap_servers="localhost:9092")))
    monkeypatch.setattr(lessons.time, "monotonic", _monotonic_from([0.0, 0.1, 6.0, 6.1, 6.2, 6.3]))
    monkeypatch.setattr(lessons, "upsert_run_embedding", _upsert_run_embedding)
    monkeypatch.setattr(lessons, "count_run_embeddings_for_trace", _count_embeddings_for_trace)
    monkeypatch.setattr(aiokafka, "AIOKafkaConsumer", _Consumer)

    learning_log_path = tmp_path / "learning.jsonl"
    details = await lessons.verify_learning_pipeline(
        session_id="sess-verify-success",
        trace_id="trace-verify-success",
        learning_log_path=learning_log_path,
        goal="digikala price extraction",
        user_id="user-verify",
        last_error="",
    )

    assert details["kafka"]["ok"] is True
    assert details["kafka"]["attempts_made"] == 2
    assert details["kafka"]["events_found"] == 1
    assert details["kafka"]["observed_probe_events"] >= 1
    assert isinstance(store._cache.get("runtime_lessons:user-verify"), list)

    rows = [json.loads(line) for line in learning_log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert any(row.get("type") == "learning_verification" for row in rows)


@pytest.mark.asyncio
async def test_verify_learning_pipeline_fails_after_three_kafka_attempts(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    store = _FakeStateStore()
    emitted: list[tuple[EventType, dict[str, object]]] = []

    async def _get_state_store() -> _FakeStateStore:
        return store

    class _Emitter:
        @staticmethod
        async def emit(event_type: EventType, payload: dict[str, object]) -> None:
            emitted.append((event_type, dict(payload)))

    class _Consumer:
        def __init__(self, *args, **kwargs) -> None:  # noqa: ANN002, ANN003
            _ = args, kwargs

        async def start(self) -> None:
            return None

        async def stop(self) -> None:
            return None

        async def getmany(self, timeout_ms: int, max_records: int) -> dict:
            _ = timeout_ms, max_records
            return {}

    async def _upsert_should_not_run(**kwargs) -> str:  # noqa: ANN003
        _ = kwargs
        raise AssertionError("qdrant upsert should not run after kafka verification failure")

    async def _count_should_not_run(**kwargs) -> int:  # noqa: ANN003
        _ = kwargs
        raise AssertionError("qdrant count should not run after kafka verification failure")

    import aiokafka  # noqa: PLC0415

    monkeypatch.setattr(lessons, "StateStore", _FakeStateStore)
    monkeypatch.setattr(lessons, "get_state_store", _get_state_store)
    monkeypatch.setattr(lessons, "EventEmitter", _Emitter)
    monkeypatch.setattr(lessons, "get_settings", lambda: SimpleNamespace(kafka=SimpleNamespace(bootstrap_servers="localhost:9092")))
    monkeypatch.setattr(
        lessons.time,
        "monotonic",
        _monotonic_from([0.0, 0.1, 6.0, 6.1, 6.2, 12.0, 12.1, 12.2, 18.0]),
    )
    monkeypatch.setattr(lessons, "upsert_run_embedding", _upsert_should_not_run)
    monkeypatch.setattr(lessons, "count_run_embeddings_for_trace", _count_should_not_run)
    monkeypatch.setattr(aiokafka, "AIOKafkaConsumer", _Consumer)

    with pytest.raises(RuntimeError, match="kafka_learning_verification_failed"):
        await lessons.verify_learning_pipeline(
            session_id="sess-verify-fail",
            trace_id="trace-verify-fail",
            learning_log_path=tmp_path / "learning-fail.jsonl",
            goal="digikala price extraction",
            user_id="user-verify",
            last_error="timeout",
        )

    probe_events = [payload for event_type, payload in emitted if event_type == EventType.LEARNING_ARTIFACT and payload.get("kind") == "learning_probe"]
    assert len(probe_events) == 3
