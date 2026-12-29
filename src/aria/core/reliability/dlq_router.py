"""DLQ routing and run-level quarantine primitives."""

from __future__ import annotations

import hashlib
import json
import re
import traceback
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from aria.adapters.redis.state_store import get_state_store
from aria.core.events.envelope_contract import build_envelope
from aria.models.events import EventEnvelope, EventType


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


_VOLATILE_PAYLOAD_KEYS = {
    "event_id",
    "session_id",
    "trace_id",
    "run_id",
    "step_id",
    "request_id",
    "call_id",
    "idempotency_key",
    "operation_id",
    "action_id",
    "correlation_id",
    "causation_id",
    "parent_event_id",
    "timestamp",
    "created_at",
    "updated_at",
    "occurred_at",
    "nonce",
    "token",
    "secret",
    "password",
}
_UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$", re.IGNORECASE)
_HEX_PATTERN = re.compile(r"^[0-9a-f]{24,}$", re.IGNORECASE)
_LONG_INT_PATTERN = re.compile(r"^\d{8,}$")
_ISO_TS_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}t\d{2}:\d{2}:\d{2}", re.IGNORECASE)


@dataclass(frozen=True)
class QuarantineDecision:
    """Result of quarantine policy evaluation."""

    quarantined: bool
    failures: int
    threshold: int
    expires_at: str | None


class RunQuarantineManager:
    """Track repeated run-level failures and quarantine poisoned runs."""

    def __init__(self, *, failure_threshold: int = 5, ttl_seconds: int = 1800) -> None:
        self._failure_threshold = max(1, int(failure_threshold))
        self._ttl_seconds = max(60, int(ttl_seconds))

    def _key(self, run_id: str) -> str:
        return f"reliability:quarantine:{run_id}"

    async def get(self, run_id: str) -> dict[str, Any] | None:
        store = await get_state_store()
        payload = await store.cache_get(self._key(str(run_id)))
        return payload if isinstance(payload, dict) else None

    async def is_quarantined(self, run_id: str) -> bool:
        payload = await self.get(run_id)
        return bool(payload and payload.get("quarantined"))

    async def record_failure(self, run_id: str, *, reason: str) -> QuarantineDecision:
        safe_run = str(run_id or "unknown-run")
        store = await get_state_store()
        key = self._key(safe_run)
        payload = await store.cache_get(key)
        state = payload if isinstance(payload, dict) else {}
        failures = int(state.get("failures", 0)) + 1
        quarantined = failures >= self._failure_threshold
        expires_at = _utc_now_iso()
        record = {
            "run_id": safe_run,
            "failures": failures,
            "quarantined": quarantined,
            "reason": str(reason),
            "updated_at": _utc_now_iso(),
            "expires_at": expires_at,
        }
        await store.cache_set(key, record, ttl=self._ttl_seconds)
        return QuarantineDecision(
            quarantined=quarantined,
            failures=failures,
            threshold=self._failure_threshold,
            expires_at=expires_at,
        )

    async def clear(self, run_id: str) -> None:
        store = await get_state_store()
        await store.cache_delete(self._key(str(run_id)))


def _normalize_scalar(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return "<num>"
    if isinstance(value, str):
        normalized = value.strip().lower()
        if not normalized:
            return ""
        if _UUID_PATTERN.match(normalized):
            return "<uuid>"
        if _HEX_PATTERN.match(normalized):
            return "<hex>"
        if _LONG_INT_PATTERN.match(normalized):
            return "<long-int>"
        if _ISO_TS_PATTERN.match(normalized):
            return "<timestamp>"
        if len(normalized) > 120:
            return f"<str:{len(normalized)}>"
        return normalized
    return str(type(value).__name__)


def _normalize_payload(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, dict):
        normalized: dict[str, Any] = {}
        for raw_key in sorted(value.keys(), key=lambda item: str(item)):
            key = str(raw_key)
            if key.lower() in _VOLATILE_PAYLOAD_KEYS:
                continue
            normalized_value = _normalize_payload(value.get(raw_key))
            if normalized_value in (None, "", {}, []):
                continue
            normalized[key] = normalized_value
        return normalized
    if isinstance(value, list):
        return [_normalize_payload(item) for item in value[:20]]
    return _normalize_scalar(value)


def _normalized_payload_digest(original_event: EventEnvelope) -> str:
    payload = original_event.payload if isinstance(original_event.payload, dict) else {}
    normalized = _normalize_payload(payload)
    blob = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _error_fingerprint(
    *,
    exc: BaseException,
    failure_class: str,
    reason_code: str,
    payload_digest: str,
) -> str:
    material = "|".join(
        [
            str(failure_class or "UNKNOWN"),
            str(reason_code or "unknown_error"),
            str(exc.__class__.__name__),
            str(payload_digest),
            "aria.dlq.fingerprint.v2",
        ],
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()[:16]


def build_dlq_event(
    *,
    original_event: EventEnvelope,
    exc: BaseException,
    failure_class: str,
    reason_code: str,
    attempts: int,
    retry_history: list[dict[str, Any]],
    handler_version: str,
    build_id: str,
    consumer_group: str,
    partition: int | None,
    offset: int | None,
) -> EventEnvelope:
    """Build structured DLQ envelope with replay-safe context."""
    tb = traceback.format_exception_only(type(exc), exc)
    summary = tb[-1].strip() if tb else str(exc)
    payload_digest = _normalized_payload_digest(original_event)
    fingerprint = _error_fingerprint(
        exc=exc,
        failure_class=failure_class,
        reason_code=reason_code,
        payload_digest=payload_digest,
    )
    payload = {
        "original_event": original_event.model_dump(mode="json"),
        "failure": {
            "failure_class": failure_class,
            "reason_code": reason_code,
            "error_type": exc.__class__.__name__,
            "error_summary": summary[:400],
            "error_fingerprint": fingerprint,
            "payload_digest": payload_digest,
        },
        "retry_history": retry_history,
        "handler_version": handler_version,
        "build_id": build_id,
        "consumer_group": consumer_group,
        "partition": partition,
        "offset": offset,
        "attempts": int(attempts),
    }
    metadata = dict(original_event.metadata or {})
    metadata.update(
        {
            "dlq_reason": summary[:400],
            "dlq_failure_class": failure_class,
            "dlq_reason_code": reason_code,
            "dlq_fingerprint": fingerprint,
            "dlq_payload_digest": payload_digest,
            "dlq_attempts": int(attempts),
            "dlq_handler_version": handler_version,
            "dlq_build_id": build_id,
            "dlq_consumer_group": consumer_group,
            "dlq_partition": partition,
            "dlq_offset": offset,
        },
    )
    return build_envelope(
        event_type=EventType.AGENT_ERROR,
        session_id=original_event.session_id,
        trace_id=original_event.trace_id,
        run_id=original_event.run_id or original_event.session_id,
        correlation_id=original_event.correlation_id or original_event.trace_id,
        causation_id=original_event.event_id,
        producer="aria.core.reliability.dlq_router",
        retry_count=0,
        parent_event_id=original_event.event_id,
        step_id=original_event.step_id,
        event_key=original_event.event_key,
        agent_role="reliability",
        trace_context=original_event.trace_context.model_dump(mode="json"),
        payload=payload,
        metadata=metadata,
    )
