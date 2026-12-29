"""Bounded task-history persistence helpers for API and WebSocket runs."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

_TASK_HISTORY_INDEX_KEY = "task_history:index:v1"
_MAX_TASK_HISTORY = 50
_TASK_HISTORY_FALLBACK: dict[str, dict[str, Any]] = {"tasks": []}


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


def _history_entry(task_id: str, state: dict[str, Any], *, existing: dict[str, Any] | None = None) -> dict[str, Any]:
    existing = dict(existing or {})
    now = _now_iso()
    result = _as_dict(state.get("result"))
    evidence = state.get("evidence_bundle_ref")
    if not evidence and isinstance(result.get("evidence_bundle_ref"), dict):
        evidence = result.get("evidence_bundle_ref")

    entry: dict[str, Any] = {
        "task_id": task_id,
        "session_id": _as_string(state.get("session_id")) or task_id,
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


def _merge_history(tasks: list[dict[str, Any]], task_id: str, state: dict[str, Any]) -> list[dict[str, Any]]:
    current = [dict(item) for item in tasks if isinstance(item, dict)]
    existing = next((item for item in current if _as_string(item.get("task_id")) == task_id), None)
    entry = _history_entry(task_id, state, existing=existing)
    without_current = [item for item in current if _as_string(item.get("task_id")) != task_id]
    return [entry, *without_current][:_MAX_TASK_HISTORY]


async def record_task_history_state(store: Any | None, task_id: str, state: dict[str, Any]) -> None:  # noqa: ANN401
    """Record or update one bounded task-history entry."""
    task_id = _as_string(task_id)
    if not task_id:
        return
    if store is None:
        _TASK_HISTORY_FALLBACK["tasks"] = _merge_history(
            list(_TASK_HISTORY_FALLBACK.get("tasks") or []),
            task_id,
            state,
        )
        return

    history = await store.get_session_state(_TASK_HISTORY_INDEX_KEY) or {}
    tasks = list(_as_dict(history).get("tasks") or [])
    merged = _merge_history(tasks, task_id, state)
    await store.set_session_state(_TASK_HISTORY_INDEX_KEY, {"tasks": merged})
    _TASK_HISTORY_FALLBACK["tasks"] = merged


async def read_task_history_state(store: Any | None) -> list[dict[str, Any]]:  # noqa: ANN401
    """Read task-history entries, falling back to in-memory state when needed."""
    if store is not None and callable(getattr(store, "get_session_state", None)):
        history = await store.get_session_state(_TASK_HISTORY_INDEX_KEY) or {}
        tasks = list(_as_dict(history).get("tasks") or [])
        if tasks:
            _TASK_HISTORY_FALLBACK["tasks"] = [dict(item) for item in tasks if isinstance(item, dict)]
            return list(_TASK_HISTORY_FALLBACK["tasks"])
    return [dict(item) for item in list(_TASK_HISTORY_FALLBACK.get("tasks") or []) if isinstance(item, dict)]
