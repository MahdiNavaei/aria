"""Adapter-side effect idempotency ledger for irreversible actions."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any
from uuid import uuid4

from aria.adapters.redis.state_store import get_state_store


class ActionSafetyClass(str, Enum):
    """Safety class used for side-effect enforcement."""

    SAFE_READ = "SAFE_READ"
    SAFE_WRITE_REVERSIBLE = "SAFE_WRITE_REVERSIBLE"
    IRREVERSIBLE_WRITE = "IRREVERSIBLE_WRITE"


@dataclass(frozen=True)
class EffectReservation:
    """Effect ledger reservation result."""

    allowed: bool
    already_applied: bool
    key: str
    owner: str
    action_class: ActionSafetyClass
    planned_effect_fingerprint: str
    observed_effect_fingerprint: str | None = None
    result_digest: str | None = None
    reason: str = ""


def _json_digest(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def classify_action(side_effect_level: str) -> ActionSafetyClass:
    """Map side-effect level to strict action class."""
    normalized = str(side_effect_level or "read").strip().lower()
    if normalized == "submit":
        return ActionSafetyClass.IRREVERSIBLE_WRITE
    if normalized == "write":
        return ActionSafetyClass.SAFE_WRITE_REVERSIBLE
    return ActionSafetyClass.SAFE_READ


def compute_effect_fingerprint(
    *,
    adapter_id: str,
    action_type: str,
    target_resource_id: str,
    normalized_payload_digest: str,
) -> str:
    """Build deterministic effect fingerprint safe for logging."""
    material = "|".join(
        [
            str(adapter_id or "adapter"),
            str(action_type or "action"),
            str(target_resource_id or "target"),
            str(normalized_payload_digest or "payload"),
            "aria.effect_fingerprint.v1",
        ],
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def infer_target_resource_id(parameters: dict[str, Any]) -> str:
    """Infer stable target resource id from execution parameters."""
    candidates = (
        parameters.get("resource_id"),
        parameters.get("url"),
        parameters.get("selector"),
        parameters.get("text"),
        parameters.get("uiref_id"),
        parameters.get("window_handle"),
        parameters.get("window_pid"),
    )
    for candidate in candidates:
        value = str(candidate or "").strip()
        if value:
            return value
    return "unknown-target"


class EffectLedger:
    """Distributed ledger to dedupe adapter-side effects."""

    def __init__(
        self,
        *,
        ttl_seconds: int = 7200,
        state_store_factory: Any | None = None,  # noqa: ANN401
    ) -> None:
        self._ttl_seconds = max(300, int(ttl_seconds))
        self._state_store_factory = state_store_factory or get_state_store

    @staticmethod
    def _ledger_key(*, tenant_id: str, idempotency_key: str) -> str:
        safe_tenant = str(tenant_id or "tenant").strip() or "tenant"
        safe_key = str(idempotency_key or "").strip()
        return f"effect:{safe_tenant}:{safe_key}"

    async def prepare(
        self,
        *,
        tenant_id: str,
        idempotency_key: str,
        adapter_id: str,
        action_type: str,
        action_class: ActionSafetyClass,
        parameters: dict[str, Any],
    ) -> EffectReservation:
        """Reserve effect execution and block duplicate irreversible actions."""
        key = self._ledger_key(tenant_id=tenant_id, idempotency_key=idempotency_key)
        payload_digest = _json_digest(dict(parameters or {}))
        planned = compute_effect_fingerprint(
            adapter_id=adapter_id,
            action_type=action_type,
            target_resource_id=infer_target_resource_id(parameters),
            normalized_payload_digest=payload_digest,
        )
        owner = f"effect-owner-{uuid4().hex}"
        if action_class == ActionSafetyClass.SAFE_READ:
            return EffectReservation(
                allowed=True,
                already_applied=False,
                key=key,
                owner=owner,
                action_class=action_class,
                planned_effect_fingerprint=planned,
                reason="safe_read",
            )
        if not str(idempotency_key or "").strip():
            return EffectReservation(
                allowed=False,
                already_applied=False,
                key=key,
                owner=owner,
                action_class=action_class,
                planned_effect_fingerprint=planned,
                reason="missing_idempotency_key",
            )

        store = await self._state_store_factory()
        existing = await store.idempotency_get(key)
        if isinstance(existing, dict):
            state = str(existing.get("state") or "").upper()
            if state == "APPLIED":
                return EffectReservation(
                    allowed=True,
                    already_applied=True,
                    key=key,
                    owner=str(existing.get("owner") or owner),
                    action_class=action_class,
                    planned_effect_fingerprint=planned,
                    observed_effect_fingerprint=str(existing.get("observed_effect_fingerprint") or ""),
                    result_digest=str(existing.get("result_digest") or ""),
                    reason="already_applied",
                )

        record = {
            "state": "PLANNED",
            "owner": owner,
            "planned_effect_fingerprint": planned,
            "action_class": action_class.value,
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        created = await store.idempotency_set_if_absent(
            key,
            record,
            ttl_seconds=self._ttl_seconds,
        )
        if created:
            return EffectReservation(
                allowed=True,
                already_applied=False,
                key=key,
                owner=owner,
                action_class=action_class,
                planned_effect_fingerprint=planned,
                reason="planned",
            )
        latest = await store.idempotency_get(key)
        if isinstance(latest, dict) and str(latest.get("state") or "").upper() == "APPLIED":
            return EffectReservation(
                allowed=True,
                already_applied=True,
                key=key,
                owner=str(latest.get("owner") or owner),
                action_class=action_class,
                planned_effect_fingerprint=planned,
                observed_effect_fingerprint=str(latest.get("observed_effect_fingerprint") or ""),
                result_digest=str(latest.get("result_digest") or ""),
                reason="already_applied",
            )
        return EffectReservation(
            allowed=False,
            already_applied=False,
            key=key,
            owner=owner,
            action_class=action_class,
            planned_effect_fingerprint=planned,
            reason="effect_in_progress",
        )

    async def finalize(
        self,
        *,
        ledger_key: str,
        owner: str,
        observed_effect_fingerprint: str,
        result_payload: dict[str, Any],
    ) -> bool:
        """Mark effect as APPLIED and persist digest."""
        store = await self._state_store_factory()
        record = {
            "state": "APPLIED",
            "owner": owner,
            "observed_effect_fingerprint": observed_effect_fingerprint,
            "result_digest": _json_digest(dict(result_payload or {})),
            "updated_at": time.time(),
        }
        return await store.idempotency_compare_and_set(
            ledger_key,
            expected_owner=owner,
            expected_state="PLANNED",
            record=record,
            ttl_seconds=self._ttl_seconds,
        )

    async def release(
        self,
        *,
        ledger_key: str,
        owner: str,
    ) -> bool:
        """Release a PLANNED reservation when execution did not commit an effect."""
        store = await self._state_store_factory()
        return await store.idempotency_release_if_matches(
            ledger_key,
            expected_owner=owner,
            expected_state="PLANNED",
        )


