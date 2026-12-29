"""Learning artifacts and verification helpers (Redis + Kafka + Qdrant).

This module intentionally avoids site-specific logic. It provides:
- action correlation logging (JSONL)
- strict learning pipeline verification
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

from aria.adapters.qdrant import get_qdrant_client
from aria.adapters.redis.state_store import StateStore, get_state_store
from aria.adapters.kafka.topics import LEARNING_ARTIFACT_TOPIC
from aria.config import get_settings
from aria.models.events import EventEnvelope, EventType
from aria.utils.events import EventEmitter
from aria.utils.logging import get_logger

logger = get_logger(__name__)
_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_RUNTIME_LESSONS_PATH = _PROJECT_ROOT / "data" / "llm" / "feedback" / "web_agent_runtime_lessons.jsonl"


def append_learning_event(*, path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
        handle.flush()


def _tokenize(text: str) -> set[str]:
    lowered = (text or "").lower()
    tokens = [t for t in lowered.replace("\n", " ").split(" ") if t.strip()]
    compact = set()
    for tok in tokens:
        tok = tok.strip(".,;:!?()[]{}\"'،؛؟")
        if len(tok) < 3:
            continue
        compact.add(tok)
    return compact


def load_file_runtime_lessons(*, goal: str, path: Path, max_items: int = 4) -> list[dict[str, Any]]:
    """Load prior runtime lessons from a JSONL file and rank by token overlap."""
    if not path.exists():
        return []
    target = _tokenize(goal)
    if not target:
        return []
    scored: list[tuple[int, dict[str, Any]]] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in reversed(lines[-400:]):
        line = line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(row, dict):
            continue
        instruction = str(row.get("instruction") or row.get("goal") or "")
        tokens = _tokenize(instruction)
        overlap = len(tokens & target)
        if overlap <= 0:
            continue
        scored.append((overlap, row))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [row for _, row in scored[: max(1, int(max_items))]]


def _stable_lesson_id(payload: dict[str, Any]) -> str:
    try:
        raw = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    except Exception:
        raw = str(payload)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


async def append_runtime_lesson(
    *,
    user_id: str,
    lesson: dict[str, Any],
    path: Path | None = None,
    ttl_seconds: int = 7 * 24 * 60 * 60,
) -> dict[str, Any]:
    """Persist a runtime lesson to disk + Redis (best-effort).

    This is used for within-run replanning and cross-session recall.
    """
    out = dict(lesson)
    out.setdefault("ts", int(time.time()))
    out.setdefault("user_id", str(user_id or "default"))
    out.setdefault("kind", "runtime_lesson")
    out["lesson_id"] = _stable_lesson_id(out)

    target = path or _RUNTIME_LESSONS_PATH
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(out, ensure_ascii=False) + "\n")
            handle.flush()
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to append runtime lesson to file", error=str(exc), path=str(target))

    try:
        store = await get_state_store()
        if isinstance(store, StateStore):
            key = f"runtime_lessons:{out['user_id']}"
            existing = await store.cache_get(key)
            lessons = list(existing) if isinstance(existing, list) else []
            lessons.append(out)
            lessons = lessons[-50:]
            await store.cache_set(key, lessons, ttl=int(ttl_seconds))
    except Exception as exc:  # noqa: BLE001
        logger.debug("Failed to append runtime lesson to Redis", error=str(exc))

    try:
        await EventEmitter.emit(
            EventType.LEARNING_ARTIFACT,
            {"kind": "runtime_lesson", "lesson_id": out.get("lesson_id"), "user_id": out.get("user_id")},
        )
    except Exception:
        # Kafka/event bus is verified elsewhere; keep runtime lesson persistence non-blocking.
        pass

    return out


async def _load_redis_runtime_lessons(*, user_id: str, max_items: int = 4) -> list[dict[str, Any]]:
    store = await get_state_store()
    if not isinstance(store, StateStore):
        return []
    key = f"runtime_lessons:{user_id}"
    payload = await store.cache_get(key)
    if not isinstance(payload, list):
        return []
    out: list[dict[str, Any]] = []
    for item in payload[-max(1, int(max_items)) :]:
        if isinstance(item, dict):
            out.append(item)
    return out


async def _search_qdrant_run_summaries(*, query: str, limit: int = 3, collection_name: str = "aria_agent_runs") -> list[dict[str, Any]]:
    client = await get_qdrant_client()
    vector = _hash_vector(query, dims=8)

    def _search() -> list[dict[str, Any]]:
        try:
            hits = client.search(
                collection_name=collection_name,
                query_vector=vector,
                limit=max(1, int(limit)),
                with_payload=True,
            )
        except Exception:
            return []
        out: list[dict[str, Any]] = []
        for hit in hits:
            payload = getattr(hit, "payload", None)
            if isinstance(payload, dict):
                out.append(payload)
        return out

    try:
        return await asyncio.to_thread(_search)
    except Exception as exc:  # noqa: BLE001
        logger.debug("Qdrant search failed", error=str(exc))
        return []


async def retrieve_cross_session_lessons(
    *,
    goal: str,
    user_id: str,
    max_items: int = 6,
) -> dict[str, Any]:
    """Retrieve lessons from file + Redis + Qdrant for similar goals."""
    file_lessons = load_file_runtime_lessons(goal=goal, path=_RUNTIME_LESSONS_PATH, max_items=max_items)
    redis_lessons = await _load_redis_runtime_lessons(user_id=user_id, max_items=max_items)
    qdrant_hits = await _search_qdrant_run_summaries(query=goal, limit=max_items)

    lessons: list[dict[str, Any]] = []
    for item in redis_lessons:
        row = {"source": "redis", **item}
        row["lesson_id"] = _stable_lesson_id(row)
        lessons.append(row)
    for item in qdrant_hits:
        row = {
            "source": "qdrant",
            "trace_id": item.get("trace_id"),
            "session_id": item.get("session_id"),
            "content": item.get("content"),
            "ts": item.get("ts"),
        }
        row["lesson_id"] = _stable_lesson_id(row)
        lessons.append(row)
    for item in file_lessons:
        row = {"source": "file", **item}
        row["lesson_id"] = _stable_lesson_id(row)
        lessons.append(row)

    # De-dup by lesson_id while preserving order.
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for row in lessons:
        lid = str(row.get("lesson_id") or "")
        if not lid or lid in seen:
            continue
        seen.add(lid)
        deduped.append(row)

    return {
        "lessons": deduped[: max(1, int(max_items))],
        "counts": {"file": len(file_lessons), "redis": len(redis_lessons), "qdrant": len(qdrant_hits)},
        "runtime_lessons_path": str(_RUNTIME_LESSONS_PATH),
    }


def _hash_vector(text: str, *, dims: int = 8) -> list[float]:
    digest = hashlib.sha256((text or "").encode("utf-8")).digest()
    size = max(1, int(dims))
    return [digest[i] / 255.0 for i in range(size)]


async def upsert_run_embedding(
    *,
    session_id: str,
    trace_id: str,
    content: str,
    vector_text: str | None = None,
    collection_name: str = "aria_agent_runs",
) -> str:
    """Store a small embedding for this run in Qdrant with trace/session payload."""
    client = await get_qdrant_client()

    from qdrant_client.http.models import Distance, PointStruct, VectorParams  # noqa: PLC0415

    dims = 8

    def _ensure_collection() -> None:
        collections = client.get_collections()
        existing = {c.name for c in collections.collections}
        if collection_name in existing:
            return
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=dims, distance=Distance.COSINE),
        )

    await asyncio.to_thread(_ensure_collection)

    point_id = str(uuid4())
    vector = _hash_vector(vector_text or content, dims=dims)
    payload = {
        "session_id": session_id,
        "trace_id": trace_id,
        "kind": "run_summary",
        "content": content[:2000],
        "ts": int(time.time()),
    }

    def _upsert() -> None:
        client.upsert(
            collection_name=collection_name,
            points=[PointStruct(id=point_id, vector=vector, payload=payload)],
        )

    await asyncio.to_thread(_upsert)
    return point_id


async def count_run_embeddings_for_trace(
    *,
    trace_id: str,
    collection_name: str = "aria_agent_runs",
) -> int:
    client = await get_qdrant_client()
    from qdrant_client.http.models import FieldCondition, Filter, MatchValue  # noqa: PLC0415

    def _count() -> int:
        return int(
            client.count(
                collection_name=collection_name,
                count_filter=Filter(
                    must=[FieldCondition(key="trace_id", match=MatchValue(value=trace_id))],
                ),
                exact=True,
            ).count
        )

    try:
        return int(await asyncio.to_thread(_count))
    except Exception as exc:  # noqa: BLE001
        logger.debug("Qdrant count failed", error=str(exc))
        return 0


async def verify_learning_pipeline(
    *,
    session_id: str,
    trace_id: str,
    learning_log_path: Path,
    goal: str | None = None,
    user_id: str | None = None,
    last_error: str | None = None,
) -> dict[str, Any]:
    """Strict verification: Redis key, Kafka event, Qdrant embedding must exist."""
    details: dict[str, Any] = {"redis": {}, "kafka": {}, "qdrant": {}}

    # Redis storage check.
    store = await get_state_store()
    if not isinstance(store, StateStore):
        raise RuntimeError("redis_state_store_required")
    await store.set_session_state(
        session_id,
        {"trace_id": trace_id, "kind": "learning_probe", "ts": int(time.time())},
    )
    loaded = await store.get_session_state(session_id)
    details["redis"] = {"ok": bool(loaded), "has_state": bool(loaded)}
    if not loaded:
        raise RuntimeError("redis_learning_storage_failed")

    if user_id and goal:
        try:
            key = f"runtime_lessons:{user_id}"
            existing = await store.cache_get(key)
            lessons = list(existing) if isinstance(existing, list) else []
            lessons.append(
                {
                    "ts": int(time.time()),
                    "goal": str(goal)[:800],
                    "trace_id": trace_id,
                    "success": True,
                    "last_error": str(last_error or "")[:300],
                },
            )
            lessons = lessons[-50:]
            await store.cache_set(key, lessons, ttl=7 * 24 * 60 * 60)
            details["redis"]["runtime_lessons_key"] = key
            details["redis"]["runtime_lessons_count"] = len(lessons)
        except Exception as exc:  # noqa: BLE001
            logger.debug("Redis runtime lesson cache write skipped", error=str(exc))

    # Kafka storage check: consume a probe event with this trace_id.
    from aiokafka import AIOKafkaConsumer  # noqa: PLC0415

    settings = get_settings().kafka
    group_id = f"verify-{session_id}-{uuid4()}"
    consumer = AIOKafkaConsumer(
        LEARNING_ARTIFACT_TOPIC,
        bootstrap_servers=settings.bootstrap_servers,
        group_id=group_id,
        auto_offset_reset="latest",
        enable_auto_commit=False,
        value_deserializer=EventEnvelope.from_kafka_message,
    )
    await consumer.start()
    try:
        probe_id = str(uuid4())
        found = 0
        observed_probe_events = 0
        attempts_made = 0
        for attempt in range(1, 4):
            attempts_made = attempt
            await EventEmitter.emit(
                EventType.LEARNING_ARTIFACT,
                {
                    "kind": "learning_probe",
                    "session_id": session_id,
                    "trace_id": trace_id,
                    "probe_id": probe_id,
                    "attempt": attempt,
                },
            )
            deadline = time.monotonic() + 5.0
            while time.monotonic() < deadline and found < 1:
                batch = await consumer.getmany(timeout_ms=500, max_records=25)
                for _tp, messages in batch.items():
                    for msg in messages:
                        event: EventEnvelope = msg.value
                        payload = event.payload if isinstance(event.payload, dict) else {}
                        if payload.get("kind") != "learning_probe":
                            continue
                        observed_probe_events += 1
                        same_probe = str(payload.get("probe_id") or "") == probe_id
                        same_trace = str(event.trace_id or "") == trace_id
                        same_session = str(payload.get("session_id") or "") == session_id
                        if same_probe or (same_trace and same_session):
                            found += 1
                            break
                    if found >= 1:
                        break
            if found >= 1:
                break
        details["kafka"] = {
            "ok": found >= 1,
            "events_found": found,
            "probe_id": probe_id,
            "attempts_made": attempts_made,
            "observed_probe_events": observed_probe_events,
        }
        if found < 1:
            raise RuntimeError("kafka_learning_verification_failed")
    finally:
        await consumer.stop()

    # Qdrant embedding storage + retrieval check.
    run_summary = f"goal={goal or ''}\ntrace_id={trace_id}\nsession_id={session_id}\nlast_error={last_error or ''}"
    point_id = await upsert_run_embedding(
        session_id=session_id,
        trace_id=trace_id,
        content=run_summary,
        vector_text=str(goal or run_summary),
    )
    count = await count_run_embeddings_for_trace(trace_id=trace_id)
    details["qdrant"] = {"ok": count >= 1, "point_id": point_id, "count": count}
    if count < 1:
        raise RuntimeError("qdrant_learning_verification_failed")

    # Persist verification detail to learning log for correlation.
    append_learning_event(
        path=learning_log_path,
        payload={
            "type": "learning_verification",
            "session_id": session_id,
            "trace_id": trace_id,
            "details": details,
        },
    )
    return details
