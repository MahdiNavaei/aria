"""Emergency break-glass control for learning artifact signing."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from aria.config import get_settings


@dataclass(slots=True)
class BreakGlassDecision:
    """Decision payload for break-glass activation."""

    active: bool
    reason_code: str
    message: str
    details: dict[str, Any]


def _parse_bool(value: str) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(raw_path: str) -> Path:
    path = Path(str(raw_path or "").strip())
    if not path.is_absolute():
        path = Path.cwd() / path
    return path.resolve()


def evaluate_break_glass(*, now: datetime | None = None) -> BreakGlassDecision:
    """Evaluate and audit break-glass activation request."""

    cfg = get_settings().learning_artifacts.break_glass
    current = now or datetime.now(UTC)
    enabled = _parse_bool(os.getenv(cfg.enabled_flag_env, ""))
    if not enabled:
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_not_enabled",
            message="Break-glass is not enabled.",
            details={},
        )

    if _parse_bool(os.getenv("CI", "")) and not _parse_bool(os.getenv(cfg.ci_drill_flag_env, "")):
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_blocked_in_ci_without_drill_flag",
            message="Break-glass is blocked in CI unless drill flag is explicitly enabled.",
            details={"ci_drill_flag_env": cfg.ci_drill_flag_env},
        )

    reason = str(os.getenv(cfg.reason_env, "") or "").strip()
    if not reason:
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_reason_missing",
            message="Break-glass requires a non-empty reason.",
            details={"reason_env": cfg.reason_env},
        )

    raw_expiry = str(os.getenv(cfg.expires_at_env, "") or "").strip()
    if not raw_expiry:
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_expiry_missing",
            message="Break-glass requires an explicit expiration timestamp.",
            details={"expires_at_env": cfg.expires_at_env},
        )
    try:
        expires_at = datetime.fromisoformat(raw_expiry.replace("Z", "+00:00"))
    except ValueError:
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_expiry_invalid_format",
            message="Break-glass expiration timestamp format is invalid.",
            details={"raw_expiry": raw_expiry},
        )
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    expires_at = expires_at.astimezone(UTC)
    ttl_seconds = int((expires_at - current).total_seconds())
    if ttl_seconds <= 0:
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_expired",
            message="Break-glass request has already expired.",
            details={"expires_at": expires_at.isoformat()},
        )
    ttl_minutes = ttl_seconds / 60.0
    if ttl_minutes > float(cfg.max_ttl_minutes):
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_ttl_exceeds_maximum",
            message="Break-glass TTL exceeds configured maximum.",
            details={"max_ttl_minutes": cfg.max_ttl_minutes, "requested_ttl_minutes": ttl_minutes},
        )

    operator = str(os.getenv(cfg.operator_env, "") or "").strip()
    if not operator or operator.lower() == "unknown":
        return BreakGlassDecision(
            active=False,
            reason_code="break_glass_operator_missing",
            message="Break-glass requires an identified operator.",
            details={},
        )
    event_payload = {
        "event_id": f"bg_{uuid4().hex[:16]}",
        "event_type": "learning_signing_break_glass_activated",
        "at": current.isoformat(),
        "expires_at": expires_at.isoformat(),
        "ttl_seconds": ttl_seconds,
        "operator": operator,
        "reason": reason,
        "source": "phase6.1",
    }
    audit_path = _resolve_path(cfg.audit_log_path)
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event_payload, ensure_ascii=False, sort_keys=True))
        handle.write("\n")

    manifest_path = _resolve_path(cfg.evidence_manifest_path)
    manifest_payload = {
        "updated_at": current.isoformat(),
        "break_glass_active": True,
        "latest_event": event_payload,
        "audit_log_path": str(audit_path),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest_payload, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    return BreakGlassDecision(
        active=True,
        reason_code="break_glass_active",
        message="Break-glass is active for signing bypass.",
        details={
            "expires_at": expires_at.isoformat(),
            "ttl_seconds": ttl_seconds,
            "audit_log_path": str(audit_path),
            "evidence_manifest_path": str(manifest_path),
            "event_id": event_payload["event_id"],
        },
    )

