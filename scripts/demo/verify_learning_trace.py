"""Offline verifier for Phase 73 learning trace artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from scripts.demo.build_phase72_learning_trace import (
    ACTION_SCHEMA_VERSION,
    LEARNING_CANDIDATE_SCHEMA_VERSION,
    LOCKED_PHASE72_TASK_ID,
    OUTCOME_SCHEMA_VERSION,
    TRACE_SCHEMA_VERSION,
)

FORBIDDEN_CANDIDATE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\benable\s+qlora\b", re.IGNORECASE),
    re.compile(r"\bqlora\s+(enabled|running|started|adapt)", re.IGNORECASE),
    re.compile(r"\benable\s+self[-_ ]?improvement\b", re.IGNORECASE),
    re.compile(r"\bself[-_ ]?improvement\s+(enabled|running|started|adapt)", re.IGNORECASE),
    re.compile(r"\bmutate\s+runtime\s+policy\b", re.IGNORECASE),
    re.compile(r"\bapply\s+runtime\s+policy\b", re.IGNORECASE),
    re.compile(r"\bauto(?:matically)?\s+apply\s+policy\b", re.IGNORECASE),
)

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
CANDIDATE_REQUIRED_FIELDS: tuple[str, ...] = (
    "schema_version",
    "candidate_id",
    "candidate_type",
    "source_task_id",
    "source_action_ids",
    "source_outcome_ids",
    "observed_pattern",
    "proposed_change",
    "expected_benefit",
    "risk_level",
    "requires_human_review",
    "apply_mode",
    "claims_runtime_mutation",
    "enables_qlora",
    "enables_self_improvement",
    "evidence_refs",
    "rejection_reason",
)
ACTION_STATUSES = {"planned", "blocked", "approved", "executed", "failed", "skipped"}
LEARNING_SIGNALS = {"positive", "negative", "neutral", "unknown"}


@dataclass(frozen=True)
class LearningTraceVerification:
    """Verification result for one Phase 73 learning trace directory."""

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
    try:
        rows: list[dict[str, Any]] = []
        for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if not line.strip():
                continue
            value = json.loads(line)
            if not isinstance(value, dict):
                errors.append(f"invalid_jsonl_row:{path.name}:{i}:not_object")
                continue
            rows.append(value)
        return rows  # noqa: TRY300
    except FileNotFoundError:
        errors.append(f"missing_file:{path.name}")
    except json.JSONDecodeError as exc:
        errors.append(f"invalid_jsonl:{path.name}:{exc}")
    return []


def _as_dict(value: object) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: object) -> list[Any]:
    return value if isinstance(value, list) else []


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _missing_fields(row: dict[str, Any], required: tuple[str, ...]) -> list[str]:
    return [field for field in required if field not in row]


def _nonempty_string(value: Any) -> bool:  # noqa: ANN401
    return isinstance(value, str) and bool(value.strip())


def _resolve_ref(path_text: str, *, trace_dir: Path, repo_root: Path) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    trace_candidate = trace_dir / path
    if trace_candidate.exists():
        return trace_candidate
    return repo_root / path


def _evidence_refs_exist(
    row: dict[str, Any],
    *,
    trace_dir: Path,
    repo_root: Path,
) -> tuple[bool, list[str]]:
    refs = row.get("evidence_refs")
    if not isinstance(refs, list) or not refs:
        return False, ["missing_evidence_refs"]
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


def _candidate_text(candidate: dict[str, Any]) -> str:
    selected = {
        "observed_pattern": candidate.get("observed_pattern"),
        "proposed_change": candidate.get("proposed_change"),
        "expected_benefit": candidate.get("expected_benefit"),
        "candidate_type": candidate.get("candidate_type"),
    }
    return json.dumps(selected, sort_keys=True)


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


def verify_learning_trace_dir(  # noqa: C901, PLR0912, PLR0915
    trace_dir: str | Path,
    *,
    repo_root: str | Path = ".",
) -> LearningTraceVerification:
    """Verify a Phase 73 learning trace directory offline."""
    trace_path = Path(trace_dir).resolve()
    repo_path = Path(repo_root).resolve()
    errors: list[str] = []
    warnings: list[str] = []

    summary = _as_dict(_load_json(trace_path / "summary.json", errors))
    manifest = _as_dict(_load_json(trace_path / "manifest.json", errors))
    actions = _load_jsonl(trace_path / "action_ledger.jsonl", errors)
    outcomes = _load_jsonl(trace_path / "outcome_ledger.jsonl", errors)
    candidates_payload = _load_json(trace_path / "learning_candidates.json", errors)
    candidates = [row for row in _as_list(candidates_payload) if isinstance(row, dict)]

    task_id = str(summary.get("task_id") or "").strip() or None
    action_ids = [str(row.get("action_id") or "") for row in actions]
    outcome_ids = [str(row.get("outcome_id") or "") for row in outcomes]
    candidate_ids = [str(row.get("candidate_id") or "") for row in candidates]
    action_id_set = {item for item in action_ids if item}
    outcome_id_set = {item for item in outcome_ids if item}
    outcome_action_ids = {str(row.get("action_id") or "") for row in outcomes}
    actions_requiring_outcome = [
        str(row.get("action_id") or "")
        for row in actions
        if str(row.get("status") or "") in {"executed", "approved"}
    ]

    for row in actions:
        missing = _missing_fields(row, ACTION_REQUIRED_FIELDS)
        errors.extend(
            f"action_missing_field:{row.get('action_id', '<unknown>')}:{field}" for field in missing
        )
        if row.get("schema_version") != ACTION_SCHEMA_VERSION:
            errors.append(f"action_bad_schema:{row.get('action_id', '<unknown>')}")
        if str(row.get("status") or "") not in ACTION_STATUSES:
            errors.append(f"action_bad_status:{row.get('action_id', '<unknown>')}")
        if str(row.get("task_id") or "") != task_id:
            errors.append(f"action_wrong_task:{row.get('action_id', '<unknown>')}")
        if not _nonempty_string(row.get("step_id")):
            errors.append(f"action_missing_step_id:{row.get('action_id', '<unknown>')}")
        if not isinstance(row.get("normalized_parameters"), dict):
            errors.append(f"action_bad_parameters:{row.get('action_id', '<unknown>')}")
        if not isinstance(row.get("safety_policy_decision"), dict):
            errors.append(f"action_bad_safety_policy:{row.get('action_id', '<unknown>')}")
        refs_ok, missing_refs = _evidence_refs_exist(row, trace_dir=trace_path, repo_root=repo_path)
        if not refs_ok:
            errors.extend(
                f"action_missing_evidence:{row.get('action_id', '<unknown>')}:{ref}"
                for ref in missing_refs
            )

    for row in outcomes:
        missing = _missing_fields(row, OUTCOME_REQUIRED_FIELDS)
        errors.extend(
            f"outcome_missing_field:{row.get('outcome_id', '<unknown>')}:{field}"
            for field in missing
        )
        if row.get("schema_version") != OUTCOME_SCHEMA_VERSION:
            errors.append(f"outcome_bad_schema:{row.get('outcome_id', '<unknown>')}")
        if str(row.get("task_id") or "") != task_id:
            errors.append(f"outcome_wrong_task:{row.get('outcome_id', '<unknown>')}")
        if str(row.get("action_id") or "") not in action_id_set:
            errors.append(f"outcome_unknown_action:{row.get('outcome_id', '<unknown>')}")
        if not isinstance(row.get("success"), bool):
            errors.append(f"outcome_success_not_bool:{row.get('outcome_id', '<unknown>')}")
        if str(row.get("learning_signal") or "") not in LEARNING_SIGNALS:
            errors.append(f"outcome_bad_learning_signal:{row.get('outcome_id', '<unknown>')}")
        refs_ok, missing_refs = _evidence_refs_exist(row, trace_dir=trace_path, repo_root=repo_path)
        if not refs_ok:
            errors.extend(
                f"outcome_missing_evidence:{row.get('outcome_id', '<unknown>')}:{ref}"
                for ref in missing_refs
            )

    for row in candidates:
        missing = _missing_fields(row, CANDIDATE_REQUIRED_FIELDS)
        errors.extend(
            f"candidate_missing_field:{row.get('candidate_id', '<unknown>')}:{field}"
            for field in missing
        )
        candidate_id = str(row.get("candidate_id") or "<unknown>")
        if row.get("schema_version") != LEARNING_CANDIDATE_SCHEMA_VERSION:
            errors.append(f"candidate_bad_schema:{candidate_id}")
        if str(row.get("source_task_id") or "") != task_id:
            errors.append(f"candidate_wrong_task:{candidate_id}")
        if row.get("requires_human_review") is not True:
            errors.append(f"candidate_requires_human_review:{candidate_id}")
        if row.get("apply_mode") != "advisory_only":
            errors.append(f"candidate_not_advisory_only:{candidate_id}")
        if row.get("claims_runtime_mutation") is True:
            errors.append(f"candidate_claims_runtime_mutation:{candidate_id}")
        if row.get("enables_qlora") is True:
            errors.append(f"candidate_enables_qlora:{candidate_id}")
        if row.get("enables_self_improvement") is True:
            errors.append(f"candidate_enables_self_improvement:{candidate_id}")
        errors.extend(
            f"candidate_unknown_action:{candidate_id}:{action_id}"
            for action_id in _as_list(row.get("source_action_ids"))
            if str(action_id) not in action_id_set
        )
        errors.extend(
            f"candidate_unknown_outcome:{candidate_id}:{outcome_id}"
            for outcome_id in _as_list(row.get("source_outcome_ids"))
            if str(outcome_id) not in outcome_id_set
        )
        text = _candidate_text(row)
        errors.extend(
            f"candidate_forbidden_text:{candidate_id}:{pattern.pattern}"
            for pattern in FORBIDDEN_CANDIDATE_PATTERNS
            if pattern.search(text)
        )
        refs_ok, missing_refs = _evidence_refs_exist(row, trace_dir=trace_path, repo_root=repo_path)
        if not refs_ok:
            errors.extend(
                f"candidate_missing_evidence:{candidate_id}:{ref}" for ref in missing_refs
            )

    checks = {
        "trace_dir_exists": trace_path.exists(),
        "summary_exists": (trace_path / "summary.json").exists(),
        "manifest_exists": (trace_path / "manifest.json").exists(),
        "action_ledger_exists": (trace_path / "action_ledger.jsonl").exists(),
        "outcome_ledger_exists": (trace_path / "outcome_ledger.jsonl").exists(),
        "learning_candidates_exists": (trace_path / "learning_candidates.json").exists(),
        "task_id_ok": task_id == LOCKED_PHASE72_TASK_ID,
        "summary_schema_ok": summary.get("schema_version") == TRACE_SCHEMA_VERSION,
        "summary_verdict_honest": str(summary.get("verdict") or "").startswith(
            "PHASE73_LEARNING_TRACE_FOUNDATION"
        ),
        "summary_advisory_only": summary.get("advisory_only") is True,
        "summary_no_runtime_policy_mutation": summary.get("claims_runtime_policy_mutation")
        is False,
        "summary_qlora_disabled": summary.get("qlora_enabled") is False,
        "summary_self_improvement_disabled": summary.get("self_improvement_enabled") is False,
        "actions_present": bool(actions),
        "outcomes_present": bool(outcomes),
        "candidates_present": bool(candidates),
        "action_ids_unique": len(action_ids) == len(action_id_set),
        "outcome_ids_unique": len(outcome_ids) == len({item for item in outcome_ids if item}),
        "candidate_ids_unique": len(candidate_ids) == len({item for item in candidate_ids if item}),
        "all_actions_have_outcomes": action_id_set.issubset(outcome_action_ids),
        "executed_or_approved_actions_have_outcomes": all(
            item in outcome_action_ids for item in actions_requiring_outcome
        ),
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

    return LearningTraceVerification(
        ok=not errors,
        trace_dir=str(trace_path),
        task_id=task_id,
        checks=checks,
        errors=errors,
        warnings=warnings,
    )


def main(argv: list[str] | None = None) -> int:
    """Run the Phase 73 learning trace verifier CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_dir", help="Path to output/phase73/learning_trace_from_phase72_*")
    parser.add_argument(
        "--repo-root", default=".", help="Repository root for relative evidence references."
    )
    parser.add_argument("--json-out", default="", help="Optional path to write verification JSON.")
    args = parser.parse_args(argv)

    result = verify_learning_trace_dir(args.trace_dir, repo_root=args.repo_root)
    payload = asdict(result)
    text = json.dumps(payload, indent=2, sort_keys=True)
    if args.json_out:
        Path(args.json_out).write_text(text, encoding="utf-8")
    sys.stdout.write(f"{text}\n")
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
