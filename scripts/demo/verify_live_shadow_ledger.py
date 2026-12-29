"""Verify Phase 73 live shadow action/outcome ledger artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from aria.core.learning.action_outcome_ledger import (
    ACTION_SCHEMA_VERSION,
    ACTION_STATUSES,
    HITL_ACTION_TYPES,
    LIVE_TRACE_SCHEMA_VERSION,
    OUTCOME_SCHEMA_VERSION,
)

OUTCOME_SIGNALS = {"positive", "negative", "neutral", "unknown"}
ACTION_REQUIRED_FIELDS: tuple[str, ...] = (
    "schema_version",
    "task_id",
    "run_id",
    "execution_id",
    "step_id",
    "action_id",
    "timestamp",
    "actor_component",
    "capability",
    "action_type",
    "input_summary",
    "normalized_parameters",
    "safety_policy_decision",
    "hitl_required",
    "hitl_request_id",
    "evidence_refs",
    "status",
    "error_summary",
    "correlation_id",
)
OUTCOME_REQUIRED_FIELDS: tuple[str, ...] = (
    "schema_version",
    "task_id",
    "action_id",
    "step_id",
    "outcome_id",
    "timestamp",
    "success",
    "status",
    "result_summary",
    "measurable_metrics",
    "error_type",
    "retry_count",
    "evidence_refs",
    "verifier_refs",
    "human_feedback",
    "learning_signal",
)
FORBIDDEN_TEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\benable\s+qlora\b", re.IGNORECASE),
    re.compile(r"\bqlora\s+(enabled|running|started|adapt)", re.IGNORECASE),
    re.compile(r"\benable\s+self[-_ ]?improvement\b", re.IGNORECASE),
    re.compile(r"\bself[-_ ]?improvement\s+(enabled|running|started|adapt)", re.IGNORECASE),
    re.compile(r"\bmutate\s+runtime\s+policy\b", re.IGNORECASE),
    re.compile(r"\bapply\s+runtime\s+policy\b", re.IGNORECASE),
)


@dataclass(frozen=True)
class LiveShadowLedgerVerification:
    """Verification result for one live shadow ledger directory."""

    ok: bool
    trace_dir: str
    task_id: str | None
    checks: dict[str, bool]
    errors: list[str]
    warnings: list[str]


def _load_json(path: Path, errors: list[str]) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        errors.append(f"missing_file:{path.name}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid_json:{path.name}:{exc}")
    return None


def _load_jsonl(path: Path, errors: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    try:
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                errors.append(f"invalid_jsonl_row:{path.name}:{i}:not_object")
                continue
            rows.append(value)
    except FileNotFoundError:
        errors.append(f"missing_file:{path.name}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid_jsonl:{path.name}:{exc}")
    return rows


def _as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _missing_fields(row: dict[str, Any], required: tuple[str, ...]) -> list[str]:
    return [field for field in required if field not in row]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_ref(path_text: str, *, trace_dir: Path, repo_root: Path) -> Path:
    candidate = Path(path_text)
    if candidate.is_absolute():
        return candidate
    trace_candidate = trace_dir / candidate
    if trace_candidate.exists():
        return trace_candidate
    return repo_root / candidate


def _evidence_refs_exist(
    row: dict[str, Any],
    *,
    trace_dir: Path,
    repo_root: Path,
) -> tuple[bool, list[str]]:
    refs = row.get("evidence_refs")
    if not isinstance(refs, list):
        return False, ["invalid_evidence_refs"]
    missing: list[str] = []
    for item in refs:
        if not isinstance(item, dict):
            missing.append("invalid_evidence_ref")
            continue
        path_text = str(item.get("path") or "").strip()
        if not path_text:
            missing.append("empty_evidence_ref_path")
            continue
        if not _resolve_ref(path_text, trace_dir=trace_dir, repo_root=repo_root).exists():
            missing.append(path_text)
    return not missing, missing


def _verify_manifest_hashes(trace_path: Path, manifest: dict[str, Any], errors: list[str]) -> bool:
    files = manifest.get("files")
    if not isinstance(files, dict) or not files:
        errors.append("manifest_missing_files")
        return False
    ok = True
    for rel, expected in files.items():
        path = trace_path / str(rel)
        if not path.exists():
            errors.append(f"manifest_file_missing:{rel}")
            ok = False
            continue
        actual = _sha256_file(path)
        if actual != str(expected):
            errors.append(f"manifest_hash_mismatch:{rel}")
            ok = False
    return ok


def _record_text(row: dict[str, Any]) -> str:
    selected = {
        "actor_component": row.get("actor_component"),
        "capability": row.get("capability"),
        "action_type": row.get("action_type"),
        "input_summary": row.get("input_summary"),
        "normalized_parameters": row.get("normalized_parameters"),
        "safety_policy_decision": row.get("safety_policy_decision"),
        "result_summary": row.get("result_summary"),
        "human_feedback": row.get("human_feedback"),
    }
    return json.dumps(selected, sort_keys=True, default=str)


def _has_forbidden_text(row: dict[str, Any]) -> list[str]:
    text = _record_text(row)
    return [pattern.pattern for pattern in FORBIDDEN_TEXT_PATTERNS if pattern.search(text)]


def _sequence_ok(rows: list[dict[str, Any]]) -> bool:
    sequence = [row.get("ledger_sequence") for row in rows if "ledger_sequence" in row]
    if not sequence:
        return True
    if not all(isinstance(item, int) for item in sequence):
        return False
    return sequence == sorted(sequence) and len(sequence) == len(set(sequence))


def verify_live_shadow_ledger_dir(  # noqa: C901, PLR0912, PLR0915
    trace_dir: str | Path,
    *,
    repo_root: str | Path = ".",
    expected_task_id: str | None = None,
) -> LiveShadowLedgerVerification:
    """Verify a live shadow ledger directory offline."""
    trace_path = Path(trace_dir).resolve()
    repo_path = Path(repo_root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    summary = _as_dict(_load_json(trace_path / "summary.json", errors))
    manifest = _as_dict(_load_json(trace_path / "manifest.json", errors))
    actions = _load_jsonl(trace_path / "action_ledger.jsonl", errors)
    outcomes = _load_jsonl(trace_path / "outcome_ledger.jsonl", errors)

    task_id = str(summary.get("task_id") or "").strip() or None
    expected = str(expected_task_id or task_id or "").strip() or None
    action_ids = [str(row.get("action_id") or "") for row in actions]
    outcome_ids = [str(row.get("outcome_id") or "") for row in outcomes]
    action_id_set = {item for item in action_ids if item}
    outcome_action_ids = {str(row.get("action_id") or "") for row in outcomes}
    actions_requiring_outcome = [
        str(row.get("action_id") or "")
        for row in actions
        if str(row.get("status") or "") in {"executed", "approved"}
    ]

    for row in actions:
        action_id = str(row.get("action_id") or "<unknown>")
        errors.extend(
            f"action_missing_field:{action_id}:{field}"
            for field in _missing_fields(row, ACTION_REQUIRED_FIELDS)
        )
        if row.get("schema_version") != ACTION_SCHEMA_VERSION:
            errors.append(f"action_bad_schema:{action_id}")
        if not str(row.get("task_id") or "").strip():
            errors.append(f"action_missing_task_id:{action_id}")
        if expected and str(row.get("task_id") or "") != expected:
            errors.append(f"action_wrong_task:{action_id}")
        if str(row.get("status") or "") not in ACTION_STATUSES:
            errors.append(f"action_bad_status:{action_id}")
        if not isinstance(row.get("normalized_parameters"), dict):
            errors.append(f"action_bad_parameters:{action_id}")
        safety = row.get("safety_policy_decision")
        if not isinstance(safety, dict):
            errors.append(f"action_bad_safety_policy:{action_id}")
            safety = {}
        if (
            row.get("action_type") in HITL_ACTION_TYPES or row.get("hitl_required") is True
        ) and not str(row.get("hitl_request_id") or "").strip():
            errors.append(f"hitl_action_missing_request_id:{action_id}")
        if row.get("action_type") == "manual_hitl_approval":
            if safety.get("hidden_approval") is True:
                errors.append(f"hidden_approval_claim:{action_id}")
            if safety.get("auto_approve") is True:
                errors.append(f"auto_approval_claim:{action_id}")
            if safety.get("automation_mode") is True:
                errors.append(f"automation_approval_claim:{action_id}")
        elif safety.get("hidden_approval") is True:
            errors.append(f"hidden_approval_claim:{action_id}")
        refs_ok, missing_refs = _evidence_refs_exist(row, trace_dir=trace_path, repo_root=repo_path)
        if not refs_ok:
            errors.extend(f"action_missing_evidence:{action_id}:{ref}" for ref in missing_refs)
        elif not row.get("evidence_refs"):
            warnings.append(f"action_no_evidence_refs:{action_id}")
        errors.extend(
            f"action_forbidden_text:{action_id}:{pattern}"
            for pattern in _has_forbidden_text(row)
        )

    for row in outcomes:
        outcome_id = str(row.get("outcome_id") or "<unknown>")
        errors.extend(
            f"outcome_missing_field:{outcome_id}:{field}"
            for field in _missing_fields(row, OUTCOME_REQUIRED_FIELDS)
        )
        if row.get("schema_version") != OUTCOME_SCHEMA_VERSION:
            errors.append(f"outcome_bad_schema:{outcome_id}")
        if not str(row.get("task_id") or "").strip():
            errors.append(f"outcome_missing_task_id:{outcome_id}")
        if expected and str(row.get("task_id") or "") != expected:
            errors.append(f"outcome_wrong_task:{outcome_id}")
        if str(row.get("action_id") or "") not in action_id_set:
            errors.append(f"outcome_unknown_action:{outcome_id}")
        if not isinstance(row.get("success"), bool):
            errors.append(f"outcome_success_not_bool:{outcome_id}")
        if str(row.get("learning_signal") or "") not in OUTCOME_SIGNALS:
            errors.append(f"outcome_bad_learning_signal:{outcome_id}")
        refs_ok, missing_refs = _evidence_refs_exist(row, trace_dir=trace_path, repo_root=repo_path)
        if not refs_ok:
            errors.extend(f"outcome_missing_evidence:{outcome_id}:{ref}" for ref in missing_refs)
        errors.extend(
            f"outcome_forbidden_text:{outcome_id}:{pattern}"
            for pattern in _has_forbidden_text(row)
        )

    evidence_required_action_types = {"browser_extract", "evidence_hash_verification"}
    for row in actions:
        action_type = str(row.get("action_type") or "")
        if (
            action_type in evidence_required_action_types
            and row.get("status") == "executed"
            and not _as_list(row.get("evidence_refs"))
        ):
            errors.append(f"action_expected_evidence:{row.get('action_id', '<unknown>')}")

    checks = {
        "trace_dir_exists": trace_path.exists(),
        "summary_exists": (trace_path / "summary.json").exists(),
        "manifest_exists": (trace_path / "manifest.json").exists(),
        "action_ledger_exists": (trace_path / "action_ledger.jsonl").exists(),
        "outcome_ledger_exists": (trace_path / "outcome_ledger.jsonl").exists(),
        "task_id_present": bool(task_id),
        "task_id_ok": expected is None or task_id == expected,
        "summary_schema_ok": summary.get("schema_version") == LIVE_TRACE_SCHEMA_VERSION,
        "summary_verdict_honest": str(summary.get("verdict") or "").startswith(
            "PHASE73_LIVE_SHADOW_LEDGER"
        ),
        "summary_advisory_only": summary.get("advisory_only") is True,
        "summary_shadow_only": summary.get("shadow_mode") == "audit_only",
        "summary_no_runtime_policy_mutation": summary.get("claims_runtime_policy_mutation")
        is False,
        "summary_qlora_disabled": summary.get("qlora_enabled") is False,
        "summary_self_improvement_disabled": summary.get("self_improvement_enabled") is False,
        "summary_runtime_behavior_unchanged": summary.get("runtime_behavior_changed") is False,
        "actions_present": bool(actions),
        "outcomes_present": bool(outcomes),
        "action_ids_unique": len(action_ids) == len(action_id_set),
        "outcome_ids_unique": len(outcome_ids) == len({item for item in outcome_ids if item}),
        "all_actions_have_outcomes": action_id_set.issubset(outcome_action_ids),
        "executed_or_approved_actions_have_outcomes": all(
            item in outcome_action_ids for item in actions_requiring_outcome
        ),
        "action_sequence_append_compatible": _sequence_ok(actions),
        "outcome_sequence_append_compatible": _sequence_ok(outcomes),
    }
    if manifest:
        checks["manifest_hashes_ok"] = _verify_manifest_hashes(trace_path, manifest, errors)
    else:
        checks["manifest_hashes_ok"] = False

    errors.extend(
        f"missing_outcome_for_action:{action_id}"
        for action_id in sorted(action_id_set - outcome_action_ids)
    )
    for name, passed in checks.items():
        if not passed:
            errors.append(f"check_failed:{name}")

    return LiveShadowLedgerVerification(
        ok=not errors,
        trace_dir=str(trace_path),
        task_id=task_id,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the live shadow ledger verifier CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_dir", help="Path to a live shadow ledger directory.")
    parser.add_argument("--repo-root", default=".", help="Repository root for evidence refs.")
    parser.add_argument("--expected-task-id", default="", help="Optional expected task id.")
    parser.add_argument("--json-out", default="", help="Optional path to write verification JSON.")
    args = parser.parse_args(argv)

    result = verify_live_shadow_ledger_dir(
        args.trace_dir,
        repo_root=args.repo_root,
        expected_task_id=args.expected_task_id or None,
    )
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
