"""Deterministic environment dynamics memory store (Phase 47, additive only)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.schemas.execution import DriftReport, StateDiffReport, StateSnapshot

_WORLD_MEMORY_VERSION = "phase47.world_memory.v1"


def append_transition(
    memory_store: dict[str, Any] | None,
    *,
    state: StateSnapshot | dict[str, Any] | None,
    action: dict[str, Any] | str | None,
    next_state: StateSnapshot | dict[str, Any] | None,
    diff_report: StateDiffReport | dict[str, Any] | None = None,
    semantic_success: bool | None = None,
    unified_failure_type: str | None = None,
    drift_report: DriftReport | dict[str, Any] | None = None,
    structured_domain_hints: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    max_transitions: int = 256,
) -> dict[str, Any]:
    """Append a normalized transition into persistent world memory (JSON-safe dict)."""
    store = _normalize_store(memory_store)
    action_payload = _normalize_action(action)
    pre_state = _snapshot_dict(state)
    post_state = _snapshot_dict(next_state)
    diff_payload = _model_or_dict(diff_report)
    drift_payload = _model_or_dict(drift_report)
    transition = {
        "version": _WORLD_MEMORY_VERSION,
        "transition_id": _hash_json(
            {
                "pre": _state_signature(pre_state),
                "action": action_payload,
                "post": _state_signature(post_state),
                "diff": (diff_payload or {}).get("diff_fingerprint"),
                "meta": metadata or {},
            }
        ),
        "domain": _state_domain(pre_state, post_state),
        "pre_state": pre_state,
        "action": action_payload,
        "post_state": post_state,
        "state_diff_report": diff_payload,
        "drift_report": drift_payload,
        "semantic_success": semantic_success,
        "unified_failure_type": str(unified_failure_type or "none"),
        "structured_domain_hints": sorted({str(x) for x in (structured_domain_hints or []) if str(x)}),
        "metadata": _json_safe_dict(metadata),
    }
    transition["transition_fingerprint"] = _hash_json(
        {k: v for k, v in transition.items() if k != "transition_fingerprint"}
    )
    transitions = list(store.get("transitions") or [])
    transitions.append(transition)
    if len(transitions) > max(1, int(max_transitions)):
        transitions = transitions[-int(max_transitions) :]
    store["transitions"] = transitions
    store["index"] = build_memory_index(store)
    store["last_transition"] = transition
    return store


def query_similar_histories(
    memory_store: dict[str, Any] | None,
    current_context: dict[str, Any] | StateSnapshot | None,
    *,
    max_items: int = 5,
) -> list[dict[str, Any]]:
    """Retrieve similar transitions based on domain/action/state fingerprints deterministically."""
    store = _normalize_store(memory_store)
    transitions = list(store.get("transitions") or [])
    if not transitions:
        return []
    ctx_state = _snapshot_dict(current_context if isinstance(current_context, dict) else _model_or_dict(current_context))
    ctx_domain = _state_domain(ctx_state, None)
    ctx_sig = _state_signature(ctx_state)
    ctx_action = _normalize_action(
        current_context.get("action") if isinstance(current_context, dict) else None,  # type: ignore[union-attr]
    )
    ranked: list[tuple[float, dict[str, Any]]] = []
    for row in transitions:
        score = 0.0
        row_domain = str(row.get("domain") or "")
        if ctx_domain and row_domain == ctx_domain:
            score += 0.4
        row_action = row.get("action") if isinstance(row.get("action"), dict) else {}
        if ctx_action and row_action:
            if str(ctx_action.get("capability") or "") == str(row_action.get("capability") or ""):
                score += 0.3
            if str(ctx_action.get("kind") or "") == str(row_action.get("kind") or ""):
                score += 0.1
        row_pre = row.get("pre_state") if isinstance(row.get("pre_state"), dict) else {}
        row_post = row.get("post_state") if isinstance(row.get("post_state"), dict) else {}
        for candidate in (row_pre, row_post):
            if ctx_sig and _state_signature(candidate) == ctx_sig:
                score += 0.3
                break
        if score <= 0.0:
            continue
        ranked.append(
            (
                score,
                {
                    "similarity_score": round(score, 4),
                    "transition_fingerprint": row.get("transition_fingerprint"),
                    "domain": row_domain,
                    "action": dict(row_action),
                    "semantic_success": row.get("semantic_success"),
                    "unified_failure_type": row.get("unified_failure_type"),
                    "state_diff_report": _json_safe_dict(row.get("state_diff_report")),
                },
            )
        )
    ranked.sort(key=lambda item: (-item[0], str(item[1].get("transition_fingerprint") or "")))
    return [item[1] for item in ranked[: max(1, int(max_items))]]


def recent_transitions(memory_store: dict[str, Any] | None, *, limit: int = 64) -> list[dict[str, Any]]:
    """Return recent transitions from memory store deterministically."""
    store = _normalize_store(memory_store)
    transitions = list(store.get("transitions") or [])
    return transitions[-max(1, int(limit)) :]


def build_memory_index(memory_store: dict[str, Any] | None) -> dict[str, Any]:
    """Build deterministic index summary over stored transitions."""
    store = _normalize_store(memory_store)
    transitions = list(store.get("transitions") or [])
    domain_counts: dict[str, int] = {}
    action_counts: dict[str, int] = {}
    effect_counts = {"true": 0, "false": 0}
    for row in transitions:
        domain = str(row.get("domain") or "unknown")
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        action = row.get("action") if isinstance(row.get("action"), dict) else {}
        cap = str(action.get("capability") or "unknown")
        action_counts[cap] = action_counts.get(cap, 0) + 1
        diff = row.get("state_diff_report") if isinstance(row.get("state_diff_report"), dict) else {}
        effect = bool(diff.get("effect_occurred"))
        effect_counts["true" if effect else "false"] += 1
    index = {
        "version": _WORLD_MEMORY_VERSION,
        "transition_count": len(transitions),
        "domain_counts": dict(sorted(domain_counts.items())),
        "action_counts": dict(sorted(action_counts.items())),
        "effect_counts": dict(effect_counts),
    }
    index["index_fingerprint"] = _hash_json(index)
    return index


def _normalize_store(memory_store: dict[str, Any] | None) -> dict[str, Any]:
    store = dict(memory_store or {})
    store.setdefault("version", _WORLD_MEMORY_VERSION)
    store["transitions"] = [dict(x) for x in list(store.get("transitions") or []) if isinstance(x, dict)]
    if not isinstance(store.get("index"), dict):
        store["index"] = {}
    return store


def _snapshot_dict(state: StateSnapshot | dict[str, Any] | None) -> dict[str, Any] | None:
    if state is None:
        return None
    if hasattr(state, "model_dump"):
        try:
            payload = state.model_dump(mode="json")
            return payload if isinstance(payload, dict) else None
        except Exception:
            return None
    if isinstance(state, dict):
        return _json_safe_dict(state)
    return None


def _normalize_action(action: dict[str, Any] | str | None) -> dict[str, Any]:
    if isinstance(action, str):
        return {"kind": "capability", "capability": action.strip(), "parameters_fingerprint": None}
    if not isinstance(action, dict):
        return {"kind": "unknown", "capability": None, "parameters_fingerprint": None}
    capability = str(action.get("capability") or action.get("action") or "").strip() or None
    params = action.get("parameters")
    if isinstance(params, dict):
        try:
            params_raw = json.dumps(params, sort_keys=True, ensure_ascii=False, default=str)
        except Exception:
            params_raw = str(params)
        params_fp = hashlib.sha256(params_raw.encode("utf-8")).hexdigest()[:16]
    else:
        params_fp = None
    return {
        "kind": str(action.get("kind") or "capability"),
        "capability": capability,
        "parameters_fingerprint": params_fp,
        "intent": str(action.get("intent") or "")[:120] or None,
    }


def _state_domain(pre_state: dict[str, Any] | None, post_state: dict[str, Any] | None) -> str:
    for row in (pre_state, post_state):
        if isinstance(row, dict):
            domain = str(row.get("domain") or "").strip().lower()
            if domain:
                return domain
    return "unknown"


def _state_signature(state: dict[str, Any] | None) -> str | None:
    if not isinstance(state, dict):
        return None
    return str(
        state.get("state_fingerprint")
        or state.get("primary_signature")
        or state.get("visible_content_hash")
        or ""
    ) or None


def _model_or_dict(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if hasattr(value, "model_dump"):
        try:
            payload = value.model_dump(mode="json")
            return payload if isinstance(payload, dict) else None
        except Exception:
            return None
    if isinstance(value, dict):
        return _json_safe_dict(value)
    return None


def _json_safe_dict(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    out: dict[str, Any] = {}
    for k, v in value.items():
        key = str(k)
        if isinstance(v, (str, int, float, bool)) or v is None:
            out[key] = v
        elif isinstance(v, dict):
            out[key] = _json_safe_dict(v)
        elif isinstance(v, list):
            out[key] = _json_safe_list(v)
        else:
            out[key] = str(v)
    return out


def _json_safe_list(values: list[Any]) -> list[Any]:
    out: list[Any] = []
    for v in values:
        if isinstance(v, (str, int, float, bool)) or v is None:
            out.append(v)
        elif isinstance(v, dict):
            out.append(_json_safe_dict(v))
        elif isinstance(v, list):
            out.append(_json_safe_list(v))
        else:
            out.append(str(v))
    return out


def _hash_json(value: Any) -> str:
    try:
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False, default=str, separators=(",", ":"))
    except Exception:
        raw = str(value)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]
