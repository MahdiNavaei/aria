from __future__ import annotations

import hashlib
import json
from typing import Iterable

from scripts.engine.models import TriageResult, ValidationResult


def _stable_hash(payload: object) -> str:
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def _collect_failures(validator_results: Iterable[ValidationResult]) -> list[str]:
    failures: list[str] = []
    for item in validator_results:
        failures.extend(item.failures)
    return failures


def _map_failure_to_code(runtime_error: str, failures: list[str]) -> tuple[str, str]:
    text = f"{runtime_error}\n" + "\n".join(failures)
    lowered = text.lower()
    if "artifact missing" in lowered:
        return "F-ARTIFACT-MISSING", "artifact layer missing required output"
    if "artifact invalid" in lowered or "artifact schema" in lowered:
        return "F-ARTIFACT-INVALID", "artifact schema/content validation failed"
    if "kafka duplicate" in lowered:
        return "F-KAFKA-DUPE", "duplicate kafka events detected"
    if "kafka missing" in lowered or "kafka event count below threshold" in lowered:
        return "F-KAFKA-LAG", "kafka evidence missing/lagging for required sequence"
    if "ws duplicate" in lowered:
        return "F-WS-DUPE", "duplicate ws events detected"
    if "ws missing" in lowered or "ws event order mismatch" in lowered:
        return "F-WS-DROP", "required ws events missing or out of order"
    if "db" in lowered and "mismatch" in lowered:
        return "F-DB-MISMATCH", "database snapshot mismatch with expected state"
    if "hitl.pending" in lowered and "session.ended missing" in lowered:
        return "F-HITL-STUCK", "hitl flow stuck without terminalization"
    if "llm timeout" in lowered:
        return "F-LLM-TIMEOUT", "llm response timeout"
    if "timeout" in lowered:
        return "F-TOOL-TIMEOUT", "runtime timeout in tool execution path"
    return "F-NONDETERMINISM", "unclassified deterministic mismatch"


def build_triage_result(
    *,
    scenario_id: str,
    attempt_kind: str,
    attempt_index: int,
    runtime_success: bool,
    runtime_error: str,
    validator_results: list[ValidationResult],
) -> TriageResult:
    failures = _collect_failures(validator_results)
    if runtime_success and not failures and all(item.passed for item in validator_results):
        triage_code = "PASS"
        triage_reason = "all checks passed"
    else:
        triage_code, triage_reason = _map_failure_to_code(runtime_error, failures)

    failure_signature = _stable_hash(
        {
            "triage_code": triage_code,
            "runtime_error": runtime_error,
            "failures": sorted(failures),
        },
    )
    return TriageResult(
        scenario_id=scenario_id,
        attempt_kind=attempt_kind,
        attempt_index=attempt_index,
        triage_code=triage_code,
        triage_reason=triage_reason,
        failure_signature=failure_signature,
        runtime_success=runtime_success,
        runtime_error=runtime_error,
        validator_results=validator_results,
    )

