"""Bounded task history with independent per-principal indexes."""

from __future__ import annotations

import hashlib
from datetime import UTC, datetime
from typing import Any

_MAX_TASK_HISTORY = 50
_UNOWNED_PARTITION = "__unowned__"
_TASK_HISTORY_FALLBACK: dict[str, list[dict[str, Any]]] = {}


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_string(value: Any) -> str:
    return str(value or "").strip()


def _normalize_hitl_response(value: Any) -> Any:  # noqa: ANN401
    if isinstance(value, dict):
        return value
    text = _as_string(value)
    return text or None


def _owner_id(state: dict[str, Any], owner_id: str | None = None) -> str:
    return _as_string(owner_id) or _as_string(state.get("owner_id")) or _as_string(state.get("user_id")) or _UNOWNED_PARTITION


def _history_key(owner_id: str) -> str:
    owner_hash = hashlib.sha256(owner_id.encode("utf-8")).hexdigest()\n    return f"task_history:{owner_hash}:index:v1"


def _history_entry(
    task_id: str,
    state: dict[str, Any],
    *,
    owner_id: str,
    existing: dict[str, Any] | None = None,
) -> dict[str, Any]:
    existing = dict(existing or {})
    now = _now_iso()
    result = _as_dict(state.get("result"))
    evidence = state.get("evidence_bundle_ref")
    if not evidence and isinstance(result.get("evidence_bundle_ref"), dict):
        evidence = result.get("evidence_bundle_ref")

    entry: dict[str, Any] = {
        "task_id": task_id,
        "session_id": _as_string(state.get("session_id")) or task_id,
        "owner_id": owner_id,
        "goal": _as_string(state.get("goal")) or _as_string(existing.get("goal")),
        "domain": _as_string(state.get("domain")) or _as_string(existing.get("domain")),
        "status": _as_string(state.get("status")) or _as_string(existing.get("status")) or "unknown",
        "created_at": _as_string(existing.get("created_at")) or _as_string(state.get("created_at")) or now,
        "updated_at": now,
        "last_response": _as_string(state.get("last_response")) or _as_string(existing.get("last_response")),
        "hitl_pending": bool(state.get("hitl_pending", existing.get("hitl_pending", False))),
    }
    if result:
        entry["result"] = result
    elif isinstance(existing.get("result"), dict):
        entry["result"] = existing["result"]
    if isinstance(evidence, dict):
        entry["evidence_bundle_ref"] = evidence
    elif isinstance(existing.get("evidence_bundle_ref"), dict):
        entry["evidence_bundle_ref"] = existing["evidence_bundle_ref"]
    hitl_response = _normalize_hitl_response(state.get("hitl_response"))
    existing_hitl_response = _normalize_hitl_response(existing.get("hitl_response"))
    if hitl_response is not None:
        entry["hitl_response"] = hitl_response
    elif existing_hitl_response is not None:
        entry["hitl_response"] = existing_hitl_response
    if state.get("error"):
        entry["error"] = _as_string(state.get("error"))
    if state.get("error_code"):
        entry["error_code"] = _as_string(state.get("error_code"))
    return entry


def _merge_history(
    tasks: list[dict[str, Any]],
    task_id: str,
    state: dict[str, Any],
    *,
    owner_id: str,
) -> list[dict[str, Any]]:
    current = [dict(item) for item in tasks if isinstance(item, dict)]
    existing = next((item for item in current if _as_string(item.get("task_id")) == task_id), None)
    entry = _history_entry(task_id, state, owner_id=owner_id, existing=existing)
    without_current = [item for item in current if _as_string(item.get("task_id")) != task_id]
    return [entry, *without_current][:_MAX_TASK_HISTORY]


async def record_task_history_state(
    store: Any | None,
    task_id: str,
    state: dict[str, Any],
    *,
    owner_id: str | None = None,
) -> None:  # noqa: ANN401
    """Record one task in the authenticated owner's history partition."""
    task_id = _as_string(task_id)
    if not task_id:
        return
    partition = _owner_id(state, owner_id)
    if store is None:
        _TASK_HISTORY_FALLBACK[partition] = _merge_history(
            list(_TASK_HISTORY_FALLBACK.get(partition) or []),
            task_id,
            state,
            owner_id=partition,
        )
        return

    key = _history_key(partition)
    history = await store.get_session_state(key) or {}
    tasks = list(_as_dict(history).get("tasks") or [])
    merged = _merge_history(tasks, task_id, state, owner_id=partition)
    await store.set_session_state(key, {"tasks": merged})
    _TASK_HISTORY_FALLBACK[partition] = merged


async def read_task_history_state(
    store: Any | None,
    *,
    owner_id: str = _UNOWNED_PARTITION,
) -> list[dict[str, Any]]:
    """Read only one principal's bounded history partition."""
    partition = _as_string(owner_id) or _UNOWNED_PARTITION
    if store is not None and callable(getattr(store, "get_session_state", None)):
        history = await store.get_session_state(_history_key(partition)) or {}
        tasks = list(_as_dict(history).get("tasks") or [])
        if tasks:
            filtered = [
                dict(item)
                for item in tasks
                if isinstance(item, dict) and _as_string(item.get("owner_id")) == partition
            ]
            _TASK_HISTORY_FALLBACK[partition] = filtered
            return list(filtered)
    return [
        dict(item)
        for item in list(_TASK_HISTORY_FALLBACK.get(partition) or [])
        if isinstance(item, dict) and _as_string(item.get("owner_id")) == partition
    ]
