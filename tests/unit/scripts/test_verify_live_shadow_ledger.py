from __future__ import annotations

import hashlib
import json

from aria.core.learning.action_outcome_ledger import ActionOutcomeLedgerWriter, artifact_ref
from scripts.demo.verify_live_shadow_ledger import verify_live_shadow_ledger_dir


def _canonical_json(value: object) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def _load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _write_json(path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def _write_jsonl(path, rows: list[dict[str, object]]) -> None:
    path.write_text("".join(f"{_canonical_json(row)}\n" for row in rows), encoding="utf-8")


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _refresh_manifest(trace_dir) -> None:
    summary = _load_json(trace_dir / "summary.json")
    summary["action_count"] = len(_load_jsonl(trace_dir / "action_ledger.jsonl"))
    summary["outcome_count"] = len(_load_jsonl(trace_dir / "outcome_ledger.jsonl"))
    _write_json(trace_dir / "summary.json", summary)
    _write_json(
        trace_dir / "manifest.json",
        {
            "schema_version": "phase73.live_shadow_ledger.manifest.v1",
            "task_id": summary["task_id"],
            "files": {
                "action_ledger.jsonl": _sha(trace_dir / "action_ledger.jsonl"),
                "outcome_ledger.jsonl": _sha(trace_dir / "outcome_ledger.jsonl"),
                "summary.json": _sha(trace_dir / "summary.json"),
            },
        },
    )


def _valid_trace(tmp_path):
    trace_dir = tmp_path / "trace"
    evidence = tmp_path / "evidence.json"
    evidence.write_text("{}", encoding="utf-8")
    writer = ActionOutcomeLedgerWriter(task_id="task-live", trace_dir=trace_dir)
    writer.append_action_outcome(
        action_kwargs={
            "step_id": "hitl",
            "actor_component": "human_operator",
            "capability": "hitl.respond",
            "action_type": "manual_hitl_approval",
            "input_summary": "Manual approval.",
            "normalized_parameters": {"request_id": "risk-1"},
            "safety_policy_decision": {
                "decision": "approved_by_human",
                "auto_approve": False,
                "automation_mode": False,
                "hidden_approval": False,
            },
            "hitl_required": True,
            "hitl_request_id": "risk-1",
            "status": "approved",
            "correlation_seed": "hitl",
        },
        success=True,
        outcome_status="accepted",
        result_summary="HITL accepted.",
        human_feedback={"request_id": "risk-1", "action": "approve"},
        learning_signal="positive",
    )
    writer.append_action_outcome(
        action_kwargs={
            "step_id": "step_2",
            "actor_component": "hand.executor",
            "capability": "web.extract",
            "action_type": "browser_extract",
            "input_summary": "Read-only extract.",
            "normalized_parameters": {"mode": "python_downloads_richer_private"},
            "safety_policy_decision": {"decision": "allow"},
            "evidence_refs": [artifact_ref(evidence)],
            "status": "executed",
            "correlation_seed": "extract",
        },
        success=True,
        outcome_status="completed",
        result_summary="Extraction completed.",
        learning_signal="positive",
    )
    return trace_dir


def test_verify_live_shadow_ledger_accepts_valid_trace(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is True
    assert verification.errors == []


def test_verify_live_shadow_ledger_rejects_executed_action_without_outcome(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    _write_jsonl(trace_dir / "outcome_ledger.jsonl", [])
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("missing_outcome_for_action:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_hitl_approval_without_request_id(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[0]["hitl_request_id"] = None
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("hitl_action_missing_request_id:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_hidden_approval_claim(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[0]["safety_policy_decision"]["hidden_approval"] = True
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("hidden_approval_claim:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_qlora_or_self_improvement_claim(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[1]["input_summary"] = "Enable QLoRA and self-improvement for this task."
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("action_forbidden_text:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_runtime_policy_mutation_claim(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[1]["input_summary"] = "Mutate runtime policy based on this success."
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("action_forbidden_text:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_malformed_schema_version(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    actions[1]["schema_version"] = "bad"
    _write_jsonl(trace_dir / "action_ledger.jsonl", actions)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("action_bad_schema:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_unknown_action_referenced_by_outcome(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    outcomes = _load_jsonl(trace_dir / "outcome_ledger.jsonl")
    outcomes[0]["action_id"] = "missing-action"
    _write_jsonl(trace_dir / "outcome_ledger.jsonl", outcomes)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert any(error.startswith("outcome_unknown_action:") for error in verification.errors)


def test_verify_live_shadow_ledger_rejects_missing_task_id(tmp_path) -> None:
    trace_dir = _valid_trace(tmp_path)
    summary = _load_json(trace_dir / "summary.json")
    summary["task_id"] = ""
    _write_json(trace_dir / "summary.json", summary)
    _refresh_manifest(trace_dir)

    verification = verify_live_shadow_ledger_dir(trace_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert "check_failed:task_id_present" in verification.errors
