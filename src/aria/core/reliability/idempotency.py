"""Deterministic idempotency model for run/step/action events."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any
from uuid import uuid4

from aria.adapters.redis.state_store import get_state_store
from aria.models.events import EventEnvelope, EventType


class IdempotencyState(str, Enum):
    """Persisted idempotency states."""

    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"
    EXPIRED = "EXPIRED"


class ReservationStatus(str, Enum):
    """Result status for reserve operation."""

    ACQUIRED = "acquired"
    COMPLETE = "complete"
    IN_PROGRESS = "in_progress"
    REACQUIRED_AFTER_EXPIRE = "reacquired_after_expire"
    FAILED = "failed"


@dataclass(frozen=True)
class IdempotencyReservation:
    """Reservation response for one idempotency key."""

    status: ReservationStatus
    key: str
    owner: str
    operation: str
    cached_result: dict[str, Any] | None = None
    reason: str = ""
    inprogress_age_seconds: float | None = None

    @property
    def acquired(self) -> bool:
        return self.status in {ReservationStatus.ACQUIRED, ReservationStatus.REACQUIRED_AFTER_EXPIRE}


def _canonical_json(value: Any) -> str:  # noqa: ANN401
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def _now_seconds() -> float:
    return time.time()


def _infer_operation(event: EventEnvelope) -> str:
    if event.event_type == EventType.SESSION_STARTED:
        return "run.start"
    if event.event_type == EventType.BRAIN_STEP_STARTED:
        return "run.step.start"
    if event.event_type == EventType.BRAIN_STEP_COMPLETED:
        return "run.step.end"
    if event.event_type == EventType.HAND_EXECUTION_STARTED:
        return "action_request"
    if event.event_type in {EventType.HAND_EXECUTION_COMPLETED, EventType.HAND_EXECUTION_FAILED}:
        return "action_result"
    return event.event_type.value


def build_idempotency_key(
    *,
    run_id: str,
    step_id: str,
    action_id: str,
    purpose: str,
    tenant_context: str,
) -> str:
    """Build deterministic non-guessable idempotency key."""
    material = "|".join(
        [
            str(run_id or "run"),
            str(step_id or "step"),
            str(action_id or "action"),
            str(purpose or "purpose"),
            str(tenant_context or "tenant"),
            "aria.phase2.idempotency.v1",
        ],
    )
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return f"idmp:{digest}"


def derive_event_idempotency_key(event: EventEnvelope) -> tuple[str, str]:
    """Derive run/step/action idempotency key from event envelope."""
    operation = _infer_operation(event)
    payload = event.payload if isinstance(event.payload, dict) else {}
    metadata = event.metadata if isinstance(event.metadata, dict) else {}
    run_id = str(event.run_id or event.session_id or "run")
    step_id = str(event.step_id or payload.get("step_id") or metadata.get("step_id") or "step")
    action_id = str(
        payload.get("action_id")
        or payload.get("call_id")
        or metadata.get("call_id")
        or payload.get("request_id")
        or event.event_id
    )
    tenant_context = str(
        metadata.get("tenant_id")
        or metadata.get("user_id")
        or payload.get("tenant_id")
        or payload.get("user_id")
        or event.session_id
    )
    return build_idempotency_key(
        run_id=run_id,
        step_id=step_id,
        action_id=action_id,
        purpose=operation,
        tenant_context=tenant_context,
    ), operation


class IdempotencyCoordinator:
    """Distributed idempotency coordinator backed by Redis state store."""

    def __init__(
        self,
        *,
        ttl_seconds: int = 3600,
        inprogress_lease_seconds: int = 120,
    ) -> None:
        self._ttl_seconds = max(60, int(ttl_seconds))
        self._inprogress_lease_seconds = max(15, int(inprogress_lease_seconds))

    async def reserve_for_event(self, event: EventEnvelope) -> IdempotencyReservation:
        """Reserve idempotency record for event processing."""
        key, operation = derive_event_idempotency_key(event)
        operation_digest = hashlib.sha256(
            _canonical_json({"event_id": event.event_id, "event_type": event.event_type.value, "payload": event.payload}).encode("utf-8"),
        ).hexdigest()
        return await self.reserve(key=key, operation=operation, operation_digest=operation_digest)

    async def reserve(
        self,
        *,
        key: str,
        operation: str,
        operation_digest: str,
    ) -> IdempotencyReservation:
        """Reserve key for processing with stale IN_PROGRESS recovery."""
        owner = f"owner-{uuid4().hex}"
        store = await get_state_store()
        now = _now_seconds()

        existing = await store.idempotency_get(key)
        if isinstance(existing, dict):
            existing_state = str(existing.get("state") or "").upper()
            if existing_state == IdempotencyState.COMPLETE.value:
                payload = existing.get("result_payload")
                cached = payload if isinstance(payload, dict) else None
                return IdempotencyReservation(
                    status=ReservationStatus.COMPLETE,
                    key=key,
                    owner=str(existing.get("owner") or owner),
                    operation=operation,
                    cached_result=cached,
                    reason="cached_complete",
                )
            if existing_state == IdempotencyState.IN_PROGRESS.value:
                updated_at = float(existing.get("updated_at") or existing.get("created_at") or now)
                age = max(0.0, now - updated_at)
                if age < self._inprogress_lease_seconds:
                    return IdempotencyReservation(
                        status=ReservationStatus.IN_PROGRESS,
                        key=key,
                        owner=str(existing.get("owner") or ""),
                        operation=operation,
                        reason="active_in_progress",
                        inprogress_age_seconds=age,
                    )
                stale_owner = str(existing.get("owner") or "")
                expired_record = {
                    "state": IdempotencyState.EXPIRED.value,
                    "owner": stale_owner,
                    "updated_at": now,
                    "operation": operation,
                    "operation_digest": operation_digest,
                    "reason": "lease_expired",
                }
                await store.idempotency_compare_and_set(
                    key,
                    expected_owner=stale_owner,
                    expected_state=IdempotencyState.IN_PROGRESS.value,
                    record=expired_record,
                    ttl_seconds=self._ttl_seconds,
                )

        record = {
            "state": IdempotencyState.IN_PROGRESS.value,
            "owner": owner,
            "operation": operation,
            "operation_digest": operation_digest,
            "created_at": now,
            "updated_at": now,
        }
        created = await store.idempotency_set_if_absent(key, record, ttl_seconds=self._ttl_seconds)
        if created:
            return IdempotencyReservation(
                status=ReservationStatus.ACQUIRED,
                key=key,
                owner=owner,
                operation=operation,
                reason="created",
            )

        latest = await store.idempotency_get(key)
        if isinstance(latest, dict) and str(latest.get("state") or "").upper() == IdempotencyState.COMPLETE.value:
            payload = latest.get("result_payload")
            return IdempotencyReservation(
                status=ReservationStatus.COMPLETE,
                key=key,
                owner=str(latest.get("owner") or owner),
                operation=operation,
                cached_result=payload if isinstance(payload, dict) else None,
                reason="cached_after_race",
            )
        if isinstance(latest, dict) and str(latest.get("state") or "").upper() == IdempotencyState.EXPIRED.value:
            expired_owner = str(latest.get("owner") or owner)
            reacquire_record = {
                "state": IdempotencyState.IN_PROGRESS.value,
                "owner": owner,
                "operation": operation,
                "operation_digest": operation_digest,
                "created_at": now,
                "updated_at": now,
            }
            reacquired = await store.idempotency_compare_and_set(
                key,
                expected_owner=expired_owner,
                expected_state=IdempotencyState.EXPIRED.value,
                record=reacquire_record,
                ttl_seconds=self._ttl_seconds,
            )
            if reacquired:
                return IdempotencyReservation(
                    status=ReservationStatus.REACQUIRED_AFTER_EXPIRE,
                    key=key,
                    owner=owner,
                    operation=operation,
                    reason="reacquired_after_expire",
                )
        return IdempotencyReservation(
            status=ReservationStatus.FAILED,
            key=key,
            owner=owner,
            operation=operation,
            reason="reservation_race",
        )

    async def complete(
        self,
        *,
        key: str,
        owner: str,
        operation: str,
        result_payload: dict[str, Any],
    ) -> bool:
        """Mark IN_PROGRESS record as COMPLETE."""
        store = await get_state_store()
        now = _now_seconds()
        payload_hash = hashlib.sha256(_canonical_json(result_payload).encode("utf-8")).hexdigest()
        record = {
            "state": IdempotencyState.COMPLETE.value,
            "owner": owner,
            "operation": operation,
            "updated_at": now,
            "result_hash": payload_hash,
            "result_payload": result_payload,
        }
        return await store.idempotency_compare_and_set(
            key,
            expected_owner=owner,
            expected_state=IdempotencyState.IN_PROGRESS.value,
            record=record,
            ttl_seconds=self._ttl_seconds,
        )

    async def expire(
        self,
        *,
        key: str,
        owner: str,
        operation: str,
        reason: str,
    ) -> bool:
        """Mark IN_PROGRESS record as EXPIRED after unrecoverable failure."""
        store = await get_state_store()
        record = {
            "state": IdempotencyState.EXPIRED.value,
            "owner": owner,
            "operation": operation,
            "updated_at": _now_seconds(),
            "reason": reason,
        }
        return await store.idempotency_compare_and_set(
            key,
            expected_owner=owner,
            expected_state=IdempotencyState.IN_PROGRESS.value,
            record=record,
            ttl_seconds=self._ttl_seconds,
        )
