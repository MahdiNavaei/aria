"""Event key/idempotency helpers for Kafka-ready ARIA events."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def build_error_hash(payload: dict[str, Any]) -> str:
    """Build stable short hash for error-centric idempotency keys."""
    code = str(payload.get("code") or payload.get("error_code") or "").strip().lower()
    message = str(payload.get("message") or payload.get("error") or "").strip().lower()
    if not code and not message:
        serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
    raw = f"{code}|{message}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def build_event_key(
    *,
    user_id: str,
    run_id: str,
    step_id: str,
    payload: dict[str, Any],
) -> str:
    """Build deterministic event idempotency key."""
    normalized_user = str(user_id or "anonymous")
    normalized_run = str(run_id or "run")
    normalized_step = str(step_id or "step")
    error_hash = build_error_hash(payload)
    return f"{normalized_user}:{normalized_run}:{normalized_step}:{error_hash}"


def privacy_safe_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return minimally redacted payload to avoid raw secret leakage."""
    sensitive_keys = {
        "password",
        "token",
        "secret",
        "api_key",
        "email",
        "phone",
        "card",
        "ssn",
        "content_raw",
    }

    def _redact(value: Any, key: str = "") -> Any:
        lowered = key.strip().lower()
        if lowered in sensitive_keys:
            return "[REDACTED]"
        if isinstance(value, dict):
            return {str(k): _redact(v, str(k)) for k, v in value.items()}
        if isinstance(value, list):
            return [_redact(item, key) for item in value]
        if isinstance(value, str) and len(value) > 800:
            return f"{value[:200]}...<truncated:{len(value)}>"
        return value

    return _redact(dict(payload or {}))

