"""Kafka topics, keys, and idempotent producer for Teacher-Judge loop."""

from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable


class KafkaTopicMap:
    """Exact topic names required by spec."""

    RUNS_EVENTS = "aria.runs.events"
    TEACHER_REQUESTS = "aria.teacher.requests"
    TEACHER_CRITIQUES = "aria.teacher.critiques"
    JUDGE_REQUESTS = "aria.judge.requests"
    JUDGE_VERDICTS = "aria.judge.verdicts"
    LEARNING_POLICY_CANDIDATES = "aria.learning.policy_candidates"
    LEARNING_POLICY_PATCHES = "aria.learning.policy_patches"
    LEARNING_MEMORY_NOTES = "aria.learning.memory_notes"
    LEARNING_EVAL_CASES = "aria.learning.eval_cases"
    LEARNING_ROLLOUT_EVENTS = "aria.learning.rollout_events"
    RETRY_T1 = "aria.retry.t1"
    RETRY_T2 = "aria.retry.t2"
    RETRY_T3 = "aria.retry.t3"

    @classmethod
    def all_topics(cls) -> list[str]:
        """Return all supported topics for teacher-judge loop."""
        return [
            cls.RUNS_EVENTS,
            cls.TEACHER_REQUESTS,
            cls.TEACHER_CRITIQUES,
            cls.JUDGE_REQUESTS,
            cls.JUDGE_VERDICTS,
            cls.LEARNING_POLICY_CANDIDATES,
            cls.LEARNING_POLICY_PATCHES,
            cls.LEARNING_MEMORY_NOTES,
            cls.LEARNING_EVAL_CASES,
            cls.LEARNING_ROLLOUT_EVENTS,
            cls.RETRY_T1,
            cls.RETRY_T2,
            cls.RETRY_T3,
        ]


class KafkaHeaderMap:
    """Canonical Kafka headers for retry stream mechanics."""

    ORIGINAL_EVENT_TS_MS = "aria_original_event_ts_ms"
    RETRY_TIER = "aria_retry_tier"
    RETRY_ATTEMPT = "aria_retry_attempt"
    ORDER_KEY = "aria_order_key"


def deterministic_error_hash(payload: dict[str, Any]) -> str:
    """Build deterministic error hash from privacy-safe payload digest."""
    code = str(payload.get("error_code") or payload.get("code") or "").strip().lower()
    message = str(payload.get("error") or payload.get("message") or "").strip().lower()
    if not code and not message:
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
    else:
        raw = f"{code}|{message}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def event_key_for(
    *,
    user_id_hash: str,
    run_id: str,
    step_id: str,
    error_payload: dict[str, Any],
) -> str:
    """Build required idempotency key: user_hash + run + step + error_hash."""
    return (
        f"{user_id_hash!s}:"
        f"{run_id!s}:"
        f"{step_id!s}:"
        f"{deterministic_error_hash(error_payload)}"
    )


def is_schema_compatible(current: str, candidate: str) -> bool:
    """Backward compatibility check by major version."""
    try:
        major_current = int(str(current).split(".", maxsplit=1)[0])
        major_candidate = int(str(candidate).split(".", maxsplit=1)[0])
    except (TypeError, ValueError):
        return False
    return major_current == major_candidate


class TeacherJudgeKafkaProducer:
    """Idempotent producer wrapper for teacher-judge loop messages."""

    def __init__(
        self,
        *,
        publish_fn: Callable[[str, dict[str, Any], str], Awaitable[None]] | None = None,
        schema_version: str = "1.0",
    ) -> None:
        """Initialize producer with a concrete schema version."""
        self._publish_fn = publish_fn
        self._schema_version = str(schema_version)
        self._seen_event_keys: set[str] = set()
        self._history: list[tuple[str, str]] = []

    async def produce(
        self,
        *,
        topic: str,
        message: dict[str, Any],
        error_payload: dict[str, Any],
    ) -> bool:
        """Emit once per deterministic event key."""
        if topic not in KafkaTopicMap.all_topics():
            msg = f"Unknown topic '{topic}'"
            raise ValueError(msg)
        candidate_schema = str(message.get("schema_version") or self._schema_version)
        if not is_schema_compatible(self._schema_version, candidate_schema):
            msg = (
                "Incompatible schema_version: "
                f"producer={self._schema_version} message={candidate_schema}"
            )
            raise ValueError(msg)
        event_key = event_key_for(
            user_id_hash=str(message.get("user_id_hash") or ""),
            run_id=str(message.get("run_id") or ""),
            step_id=str(message.get("step_id") or ""),
            error_payload=error_payload,
        )
        if event_key in self._seen_event_keys:
            return False
        self._seen_event_keys.add(event_key)
        message["event_key"] = event_key
        message.setdefault("schema_version", self._schema_version)
        if self._publish_fn is not None:
            await self._publish_fn(topic, message, event_key)
        self._history.append((topic, event_key))
        return True

    def seen_keys(self) -> set[str]:
        """Return emitted event keys."""
        return set(self._seen_event_keys)

    def history(self) -> list[tuple[str, str]]:
        """Return emitted topic/key history."""
        return list(self._history)
