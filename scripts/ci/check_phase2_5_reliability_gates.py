#!/usr/bin/env python3
"""Phase 2.5 reliability static/runtime gates."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aria.core.events.envelope_contract import build_envelope, validate_envelope
from aria.core.reliability.dlq_router import build_dlq_event
from aria.models.events import EventType


def _check_hand_idempotency_propagation(repo_root: Path) -> list[str]:
    errors: list[str] = []
    path = repo_root / "src/aria/core/hand/executor.py"
    source = path.read_text(encoding="utf-8")
    required_tokens = (
        "_effect_ledger.prepare(",
        "_effect_ledger.finalize(",
        '"idempotency_key": idempotency_key',
        '"planned_effect_fingerprint": planned_effect_fingerprint',
    )
    for token in required_tokens:
        if token not in source:
            errors.append(f"missing_token_in_hand_executor:{token}")
    return errors


def _check_envelope_identifier_enforcement() -> list[str]:
    errors: list[str] = []
    envelope = build_envelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-gate",
        trace_id="trace-gate",
        payload={"action": "click"},
    )
    result = validate_envelope(envelope, strict_mode=True, allow_legacy_envelope=False)
    if not result.valid:
        errors.append("strict_envelope_validation_failed")
    for field in ("operation_id", "action_id", "idempotency_key"):
        value = getattr(envelope, field, None)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"missing_envelope_field:{field}")
    return errors


def _check_dlq_fingerprint_reason() -> list[str]:
    errors: list[str] = []
    src = build_envelope(
        event_type=EventType.HAND_EXECUTION_STARTED,
        session_id="sess-dlq",
        trace_id="trace-dlq",
        payload={"action": "click"},
    )
    dlq = build_dlq_event(
        original_event=src,
        exc=RuntimeError("timeout"),
        failure_class="TIMEOUT",
        reason_code="timeout",
        attempts=2,
        retry_history=[{"attempt": 1, "retry": True}],
        handler_version="gate-check",
        build_id="dev",
        consumer_group="cg",
        partition=1,
        offset=10,
    )
    failure = dlq.payload.get("failure") if isinstance(dlq.payload, dict) else {}
    metadata = dlq.metadata if isinstance(dlq.metadata, dict) else {}
    if not isinstance(failure, dict):
        errors.append("dlq_failure_missing")
        return errors
    if not str(failure.get("reason_code") or "").strip():
        errors.append("dlq_reason_code_missing")
    if not str(failure.get("error_fingerprint") or "").strip():
        errors.append("dlq_fingerprint_missing")
    if not str(metadata.get("dlq_reason_code") or "").strip():
        errors.append("dlq_metadata_reason_code_missing")
    if not str(metadata.get("dlq_fingerprint") or "").strip():
        errors.append("dlq_metadata_fingerprint_missing")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase2.5 reliability gates")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    args = parser.parse_args()
    repo_root = Path(args.repo_root).resolve()

    errors: list[str] = []
    errors.extend(_check_hand_idempotency_propagation(repo_root))
    errors.extend(_check_envelope_identifier_enforcement())
    errors.extend(_check_dlq_fingerprint_reason())

    result = {"pass": not errors, "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

