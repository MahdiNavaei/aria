from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from scripts.engine.models import ScenarioExecution, ScenarioSpec, ValidationResult


def _is_empty(value: Any) -> bool:  # noqa: ANN401
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, dict, tuple, set)):
        return len(value) == 0
    return False


def _check_sequence(actual: list[str], expected: list[str]) -> bool:
    if not expected:
        return True
    pos = 0
    for item in actual:
        if item == expected[pos]:
            pos += 1
            if pos == len(expected):
                return True
    return False


def _event_types(trace: list[dict[str, Any]], *, field: str = "event_type") -> list[str]:
    return [str(item.get(field) or "").strip() for item in trace if str(item.get(field) or "").strip()]


def validate_artifact(
    *,
    spec: ScenarioSpec,
    execution: ScenarioExecution,
    attempt_dir: Path,
) -> ValidationResult:
    cfg = dict(spec.validators.get("artifact") or {})
    failures: list[str] = []
    details: dict[str, Any] = {}

    required_files = [str(item) for item in list(cfg.get("required_files") or [])]
    min_size_cfg = dict(cfg.get("min_size_bytes") or {})
    required_json_fields_cfg = dict(cfg.get("required_json_fields") or {})

    observed_files = sorted([str(path.as_posix()) for path in execution.artifact_files])
    details["observed_files"] = observed_files
    details["required_files"] = required_files

    for rel_path in required_files:
        path = (attempt_dir / rel_path).resolve()
        if not path.exists():
            failures.append(f"artifact missing: {rel_path}")
            continue
        min_size = int(min_size_cfg.get(rel_path, 1))
        size = int(path.stat().st_size)
        if size < min_size:
            failures.append(f"artifact too small: {rel_path} ({size} < {min_size})")

    for rel_path, fields_raw in required_json_fields_cfg.items():
        path = (attempt_dir / str(rel_path)).resolve()
        if not path.exists():
            failures.append(f"artifact missing for schema check: {rel_path}")
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            failures.append(f"artifact invalid json: {rel_path} ({exc})")
            continue
        if not isinstance(payload, dict):
            failures.append(f"artifact json root not object: {rel_path}")
            continue
        for field in list(fields_raw or []):
            key = str(field)
            if key not in payload:
                failures.append(f"artifact schema missing field: {rel_path}:{key}")
            elif _is_empty(payload.get(key)):
                failures.append(f"artifact schema empty field: {rel_path}:{key}")

    return ValidationResult(
        name="artifact",
        passed=not failures,
        failures=failures,
        details=details,
    )


def validate_kafka(
    *,
    spec: ScenarioSpec,
    execution: ScenarioExecution,
) -> ValidationResult:
    cfg = dict(spec.validators.get("kafka") or {})
    failures: list[str] = []
    details: dict[str, Any] = {}
    trace = list(execution.kafka_trace)
    event_types = _event_types(trace)
    details["event_types"] = event_types
    details["count"] = len(trace)

    required_fields = [str(item) for item in list(cfg.get("required_envelope_fields") or [])]
    for idx, event in enumerate(trace, start=1):
        for field in required_fields:
            value = event.get(field)
            if _is_empty(value):
                failures.append(f"kafka envelope missing field at #{idx}: {field}")

    required_event_types = [str(item) for item in list(cfg.get("required_event_types") or [])]
    if required_event_types:
        ordered = bool(cfg.get("ordered", True))
        if ordered:
            if not _check_sequence(event_types, required_event_types):
                failures.append(f"kafka event order mismatch expected_subsequence={required_event_types}")
        else:
            missing = [item for item in required_event_types if item not in event_types]
            if missing:
                failures.append(f"kafka missing required events: {missing}")

    unique_event_types = [str(item) for item in list(cfg.get("unique_event_types") or [])]
    for event_type in unique_event_types:
        count = event_types.count(event_type)
        if count > 1:
            failures.append(f"kafka duplicate event type: {event_type} count={count}")

    min_count = dict(cfg.get("min_event_type_count") or {})
    for event_type, raw_threshold in min_count.items():
        threshold = int(raw_threshold)
        count = event_types.count(str(event_type))
        if count < threshold:
            failures.append(
                f"kafka event count below threshold: {event_type} count={count} threshold={threshold}",
            )

    return ValidationResult(
        name="kafka",
        passed=not failures,
        failures=failures,
        details=details,
    )


def validate_ws(
    *,
    spec: ScenarioSpec,
    execution: ScenarioExecution,
) -> ValidationResult:
    cfg = dict(spec.validators.get("ws") or {})
    failures: list[str] = []
    details: dict[str, Any] = {}
    trace = list(execution.ws_trace)
    event_types = _event_types(trace, field="type")
    details["event_types"] = event_types
    details["count"] = len(trace)

    required_event_types = [str(item) for item in list(cfg.get("required_event_types") or [])]
    if required_event_types:
        ordered = bool(cfg.get("ordered", True))
        if ordered:
            if not _check_sequence(event_types, required_event_types):
                failures.append(f"ws event order mismatch expected_subsequence={required_event_types}")
        else:
            missing = [item for item in required_event_types if item not in event_types]
            if missing:
                failures.append(f"ws missing required events: {missing}")

    unique_event_types = [str(item) for item in list(cfg.get("unique_event_types") or [])]
    for event_type in unique_event_types:
        count = event_types.count(event_type)
        if count > 1:
            failures.append(f"ws duplicate event type: {event_type} count={count}")

    must_before_terminal = [str(item) for item in list(cfg.get("must_appear_before_terminal") or [])]
    if must_before_terminal and "session.ended" in event_types:
        terminal_idx = event_types.index("session.ended")
        for item in must_before_terminal:
            if item not in event_types:
                failures.append(f"ws required-before-terminal missing: {item}")
                continue
            if event_types.index(item) > terminal_idx:
                failures.append(f"ws required-before-terminal violation: {item}")

    min_count = dict(cfg.get("min_event_type_count") or {})
    for event_type, raw_threshold in min_count.items():
        threshold = int(raw_threshold)
        count = event_types.count(str(event_type))
        if count < threshold:
            failures.append(f"ws event count below threshold: {event_type} count={count} threshold={threshold}")

    return ValidationResult(
        name="ws",
        passed=not failures,
        failures=failures,
        details=details,
    )


def validate_db(
    *,
    spec: ScenarioSpec,
    execution: ScenarioExecution,
) -> ValidationResult:
    cfg = dict(spec.validators.get("db") or {})
    failures: list[str] = []
    details: dict[str, Any] = {}
    snapshot = dict(execution.db_snapshot or {})
    details["snapshot"] = snapshot

    required_fields = [str(item) for item in list(cfg.get("required_fields") or [])]
    for field in required_fields:
        value = snapshot.get(field)
        if _is_empty(value):
            failures.append(f"db missing required field: {field}")

    expected_tenant = str(spec.preconditions.get("tenant_id") or "").strip()
    actual_tenant = str(snapshot.get("tenant_id") or "").strip()
    if expected_tenant and actual_tenant and expected_tenant != actual_tenant:
        failures.append(f"db tenant mismatch: expected={expected_tenant} actual={actual_tenant}")

    allowed_terminal = [str(item) for item in list(cfg.get("allowed_terminal_statuses") or [])]
    if allowed_terminal:
        status = str(snapshot.get("status") or "")
        if status not in allowed_terminal:
            failures.append(f"db status out of policy: status={status} allowed={allowed_terminal}")

    if bool(cfg.get("enforce_terminal_alignment", False)):
        ws_types = _event_types(execution.ws_trace, field="type")
        kafka_types = _event_types(execution.kafka_trace)
        status = str(snapshot.get("status") or "")
        terminal_reason = str(snapshot.get("terminal_reason") or "")
        if "session.ended" not in ws_types:
            failures.append("db alignment failed: ws session.ended missing")
        if "session.ended" not in kafka_types:
            failures.append("db alignment failed: kafka session.ended missing")
        if status in {"completed", "failed", "cancelled", "expired"} and not terminal_reason:
            failures.append("db alignment failed: terminal_reason missing")

    if "expected_artifact_count" in cfg:
        expected_count = int(cfg.get("expected_artifact_count", 0))
        artifacts = list(snapshot.get("artifacts") or [])
        if len(artifacts) != expected_count:
            failures.append(f"db artifact count mismatch: expected={expected_count} actual={len(artifacts)}")

    return ValidationResult(
        name="db",
        passed=not failures,
        failures=failures,
        details=details,
    )


def run_validators(
    *,
    spec: ScenarioSpec,
    execution: ScenarioExecution,
    attempt_dir: Path,
) -> list[ValidationResult]:
    return [
        validate_artifact(spec=spec, execution=execution, attempt_dir=attempt_dir),
        validate_kafka(spec=spec, execution=execution),
        validate_ws(spec=spec, execution=execution),
        validate_db(spec=spec, execution=execution),
    ]
