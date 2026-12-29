"""Boundary baggage propagation policy utilities."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from aria.core.events.trace_context import TraceContextModel, validate_and_sanitize

_DEFAULT_POLICY = {
    "version": 1,
    "default_action": "clear",
    "boundaries": {},
}
_DEFAULT_POLICY_PATH = (
    Path(__file__).resolve().parents[4] / "contracts" / "trace" / "baggage-allowlist.yml"
)


class BoundaryPolicyResult(BaseModel):
    """Result of applying boundary policy to trace context."""

    boundary_name: str
    context: TraceContextModel
    applied: bool
    dropped_keys: list[str] = Field(default_factory=list)
    allowlisted_keys: list[str] = Field(default_factory=list)
    reason: str | None = None


def _normalize_key(value: str) -> str:
    return str(value).strip()


def _parse_policy(path: Path) -> dict[str, Any]:
    if not path.exists():
        return dict(_DEFAULT_POLICY)
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        return dict(_DEFAULT_POLICY)
    boundaries = data.get("boundaries")
    if not isinstance(boundaries, dict):
        data["boundaries"] = {}
    return data


@lru_cache(maxsize=4)
def _load_policy(path_str: str) -> dict[str, Any]:
    return _parse_policy(Path(path_str))


def apply_boundary_policy(
    context: TraceContextModel | dict[str, Any] | None,
    *,
    boundary_name: str,
    policy_path: Path | None = None,
) -> BoundaryPolicyResult:
    """Apply baggage policy for a boundary crossing.

    Default behavior for unconfigured boundaries is conservative (`clear`).
    """

    sanitized = validate_and_sanitize(context)
    normalized = sanitized.context
    policy = _load_policy(str((policy_path or _DEFAULT_POLICY_PATH).resolve()))
    boundaries = policy.get("boundaries") if isinstance(policy.get("boundaries"), dict) else {}
    boundary_cfg = boundaries.get(boundary_name, {}) if isinstance(boundaries, dict) else {}
    action = str(boundary_cfg.get("action") or policy.get("default_action") or "clear").strip().lower()
    allow_keys = boundary_cfg.get("allow_keys", [])
    allow_set = {
        _normalize_key(str(item))
        for item in allow_keys
        if _normalize_key(str(item))
    }

    baggage = dict(normalized.baggage)
    dropped_keys: list[str] = []
    if action == "allow":
        filtered_baggage = baggage
    else:
        filtered_baggage: dict[str, str] = {}
        for key, value in baggage.items():
            if key in allow_set:
                filtered_baggage[key] = value
            else:
                dropped_keys.append(key)
        baggage = filtered_baggage

    return BoundaryPolicyResult(
        boundary_name=boundary_name,
        context=TraceContextModel(
            traceparent=normalized.traceparent,
            tracestate=normalized.tracestate,
            baggage=baggage,
        ),
        applied=True,
        dropped_keys=sorted(dropped_keys),
        allowlisted_keys=sorted(allow_set),
        reason="invalid_traceparent" if sanitized.invalid_traceparent else None,
    )


def apply_boundary_policy_to_payload(
    payload: dict[str, Any] | None,
    *,
    boundary_name: str,
    policy_path: Path | None = None,
) -> tuple[dict[str, Any], BoundaryPolicyResult]:
    """Apply boundary policy to payload-style trace fields."""

    data = dict(payload or {})
    trace_context_raw = data.get("trace_context")
    has_explicit_trace = isinstance(trace_context_raw, dict) or any(
        key in data for key in ("traceparent", "tracestate", "baggage")
    )
    if not has_explicit_trace:
        result = apply_boundary_policy(
            None,
            boundary_name=boundary_name,
            policy_path=policy_path,
        )
        return data, result

    if not isinstance(trace_context_raw, dict):
        trace_context_raw = {
            "traceparent": data.get("traceparent"),
            "tracestate": data.get("tracestate"),
            "baggage": data.get("baggage"),
        }

    result = apply_boundary_policy(
        trace_context_raw,
        boundary_name=boundary_name,
        policy_path=policy_path,
    )
    data["trace_context"] = result.context.model_dump(mode="json", exclude_none=True)
    data["traceparent"] = result.context.traceparent
    data["tracestate"] = result.context.tracestate
    data["baggage"] = dict(result.context.baggage)
    return data, result


def sanitize_subprocess_env(env: dict[str, str] | None = None) -> dict[str, str]:
    """Strip baggage propagation environment variables for subprocess boundaries."""

    base = dict(env or os.environ)
    for key in ("BAGGAGE", "OTEL_BAGGAGE", "TRACEPARENT", "TRACESTATE"):
        base.pop(key, None)
    return base
