from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

from scripts.demo.build_phase72_learning_trace import (
    ACTION_SCHEMA_VERSION,
    LEARNING_CANDIDATE_SCHEMA_VERSION,
    LOCKED_PHASE72_TASK_ID,
    OUTCOME_SCHEMA_VERSION,
    TRACE_SCHEMA_VERSION,
)
from scripts.demo.verify_learning_trace import verify_learning_trace_dir


def _canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    path.write_text("".join(f"{_canonical_json(row)}\n" for row in rows), encoding="utf-8")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_manifest(trace_dir: Path) -> None:
    _write_json(
        trace_dir / "manifest.json",
        {
            "schema_version": "phase73.learning_trace.manifest.v1",
            "task_id": LOCKED_PHASE72_TASK_ID,
            "files": {
                "action_ledger.jsonl": _sha(trace_dir / "action_ledger.jsonl"),
                "outcome_ledger.jsonl": _sha(trace_dir / "outcome_ledger.jsonl"),
                "learning_candidates.json": _sha(trace_dir / "learning_candidates.json"),
                "summary.json": _sha(trace_dir / "summary.json"),
            },
        },
    )


def _valid_trace(tmp_path):
    repo_root = tmp_path / "repo"
    trace_dir = repo_root / "output" / "phase73" / "trace"
    trace_dir.mkdir(parents=True)
    evidence = repo_root / "evidence.txt"
    evidence.write_text("evidence", encoding="utf-8")
    evidence_ref = [{"path": "evidence.txt", "ref_type": "artifact"}]
    action = {
        "schema_version": ACTION_SCHEMA_VERSION,
        "task_id": LOCKED_PHASE72_TASK_ID,
        "run_id": LOCKED_PHASE72_TASK_ID,
        "execution_id": "exec-1",
        "step_id": "step_1",
        "action_id": "act_1",
        "timestamp": "2026-06-06T00:00:00Z",
        "actor_component": "hand.browser_adapter",
        "capability": "web.extract",
        "action_type": "browser_extract",
        "input_summary": "Read-only extraction",
        "normalized_parameters": {"url": "https://www.python.org/downloads/"},
        "safety_policy_decision": {"decision": "allow"},
        "hitl_required": False,
        "hitl_request_id": None,
        "evidence_refs": evidence_ref,
        "status": "executed",
        "error_summary": None,
        "correlation_id": "corr_1",
    }
    outcome = {
        "schema_version": OUTCOME_SCHEMA_VERSION,
        "task_id": LOCKED_PHASE72_TASK_ID,
        "action_id": "act_1",
        "step_id": "step_1",
        "outcome_id": "out_1",
        "timestamp": "2026-06-06T00:00:01Z",
        "success": True,
        "status": "completed",
        "result_summary": "Completed",
        "measurable_metrics": {},
        "error_type": None,
        "retry_count": 0,
        "evidence_refs": evidence_ref,
        "verifier_refs": evidence_ref,
        "human_feedback": None,
        "learning_signal": "positive",
    }
    candidate = {
        "schema_version": LEARNING_CANDIDATE_SCHEMA_VERSION,
        "candidate_id": "cand_1",
        "candidate_type": "memory_write_recommendation",
        "source_task_id": LOCKED_PHASE72_TASK_ID,
        "source_action_ids": ["act_1"],
        "source_outcome_ids": ["out_1"],
        "observed_pattern": "Completed structured extraction with evidence.",
        "proposed_change": "Create a reviewed memory recommendation before future reuse.",
        "expected_benefit": "Improves auditability without runtime behavior changes.",
        "risk_level": "low",
        "requires_human_review": True,
        "apply_mode": "advisory_only",
        "claims_runtime_mutation": False,
        "enables_qlora": False,
        "enables_self_improvement": False,
        "evidence_refs": evidence_ref,
        "rejection_reason": "",
    }
    summary = {
        "schema_version": TRACE_SCHEMA_VERSION,
        "verdict": "PHASE73_LEARNING_TRACE_FOUNDATION_READY",
        "task_id": LOCKED_PHASE72_TASK_ID,
        "advisory_only": True,
        "claims_runtime_policy_mutation": False,
        "qlora_enabled": False,
        "self_improvement_enabled": False,
    }
    _write_jsonl(trace_dir / "action_ledger.jsonl", [action])
    _write_jsonl(trace_dir / "outcome_ledger.jsonl", [outcome])
    _write_json(trace_dir / "learning_candidates.json", [candidate])
    _write_json(trace_dir / "summary.json", summary)
    _write_manifest(trace_dir)
    return repo_root, trace_dir


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_jsonl(path: Path):
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def test_verify_learning_trace_accepts_valid_trace(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is True
    assert verification.errors == []


def test_verify_learning_trace_rejects_missing_outcome_for_executed_action(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    _write_jsonl(trace_dir / "outcome_ledger.jsonl", [])
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "missing_outcome_for_action:act_1" in verification.errors
    assert "check_failed:executed_or_approved_actions_have_outcomes" in verification.errors


def test_verify_learning_trace_rejects_candidate_without_human_review(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    candidates = _load_json(trace_dir / "learning_candidates.json")
    candidates[0]["requires_human_review"] = False
    _write_json(trace_dir / "learning_candidates.json", candidates)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "candidate_requires_human_review:cand_1" in verification.errors


def test_verify_learning_trace_rejects_non_advisory_apply_mode(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    candidates = _load_json(trace_dir / "learning_candidates.json")
    candidates[0]["apply_mode"] = "active"
    _write_json(trace_dir / "learning_candidates.json", candidates)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "candidate_not_advisory_only:cand_1" in verification.errors


def test_verify_learning_trace_rejects_candidate_claiming_qlora(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    candidates = _load_json(trace_dir / "learning_candidates.json")
    candidates[0]["proposed_change"] = "Enable QLoRA adaptation for this pattern."
    _write_json(trace_dir / "learning_candidates.json", candidates)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert any(
        error.startswith("candidate_forbidden_text:cand_1:") for error in verification.errors
    )


def test_verify_learning_trace_rejects_unknown_action_reference(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    candidates = _load_json(trace_dir / "learning_candidates.json")
    candidates[0]["source_action_ids"] = ["missing-action"]
    _write_json(trace_dir / "learning_candidates.json", candidates)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "candidate_unknown_action:cand_1:missing-action" in verification.errors


def test_verify_learning_trace_rejects_missing_candidate_evidence_refs(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    candidates = _load_json(trace_dir / "learning_candidates.json")
    candidates[0]["evidence_refs"] = []
    _write_json(trace_dir / "learning_candidates.json", candidates)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "candidate_missing_evidence:cand_1:missing_evidence_refs" in verification.errors


def test_verify_learning_trace_rejects_wrong_task_id(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    summary = _load_json(trace_dir / "summary.json")
    summary["task_id"] = "wrong-task"
    _write_json(trace_dir / "summary.json", summary)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "check_failed:task_id_ok" in verification.errors


def test_verify_learning_trace_rejects_missing_action_evidence_refs(tmp_path) -> None:
    repo_root, trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[0]["evidence_refs"] = []
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _write_manifest(trace_dir)

    verification = verify_learning_trace_dir(trace_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "action_missing_evidence:act_1:missing_evidence_refs" in verification.errors
