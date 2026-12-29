from __future__ import annotations

import json

from aria.core.learning.action_outcome_ledger import ActionOutcomeLedgerWriter, artifact_ref
from scripts.demo.compare_phase73_offline_vs_live_ledger import compare_phase73_offline_vs_live


def _load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _write_jsonl(path, rows: list[dict[str, object]]) -> None:
    path.write_text(
        "".join(
            f"{json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(',', ':'))}\n"
            for row in rows
        ),
        encoding="utf-8",
    )


def _write_action(writer, *, action_type: str, evidence_ref: dict[str, str] | None = None):
    return writer.append_action_outcome(
        action_kwargs={
            "step_id": action_type,
            "actor_component": "test",
            "capability": action_type,
            "action_type": action_type,
            "input_summary": f"{action_type} action.",
            "normalized_parameters": {},
            "safety_policy_decision": {
                "decision": "approved_by_human" if "hitl" in action_type else "allow",
                "auto_approve": False,
                "automation_mode": False,
                "hidden_approval": False,
            },
            "hitl_required": "hitl" in action_type,
            "hitl_request_id": "risk-1" if "hitl" in action_type else None,
            "evidence_refs": [evidence_ref] if evidence_ref is not None else [],
            "status": "approved" if action_type == "manual_hitl_approval" else "executed",
            "correlation_seed": action_type,
        },
        success=True,
        outcome_status="completed",
        result_summary=f"{action_type} completed.",
        learning_signal="positive",
    )


def _paired_traces(tmp_path):
    evidence = tmp_path / "evidence.json"
    evidence.write_text("{}", encoding="utf-8")
    evidence_ref = artifact_ref(evidence)
    offline = tmp_path / "offline"
    live = tmp_path / "live"
    offline_writer = ActionOutcomeLedgerWriter(task_id="task-parity", trace_dir=offline)
    live_writer = ActionOutcomeLedgerWriter(task_id="task-parity", trace_dir=live)
    for action_type in (
        "task_submission",
        "resume_api_call",
        "manual_hitl_approval",
        "browser_navigate",
        "browser_extract",
        "structured_result_verification",
        "evidence_hash_verification",
    ):
        ref = (
            evidence_ref
            if action_type in {"browser_extract", "evidence_hash_verification"}
            else None
        )
        _write_action(offline_writer, action_type=action_type, evidence_ref=ref)
        _write_action(live_writer, action_type=action_type, evidence_ref=ref)
    return offline, live


def test_compare_phase73_offline_vs_live_accepts_core_parity(tmp_path) -> None:
    offline, live = _paired_traces(tmp_path)

    comparison = compare_phase73_offline_vs_live(offline, live)

    assert comparison.ok is True
    assert comparison.missing_core_action_types == []
    assert comparison.missing_live_outcomes == []
    assert comparison.hitl_coverage_ok is True
    assert comparison.evidence_ref_coverage_ok is True


def test_compare_phase73_offline_vs_live_rejects_missing_core_action(tmp_path) -> None:
    offline, live = _paired_traces(tmp_path)
    live_actions = [
        row
        for row in _load_jsonl(live / "action_ledger.jsonl")
        if row["action_type"] != "browser_extract"
    ]
    _write_jsonl(live / "action_ledger.jsonl", live_actions)

    comparison = compare_phase73_offline_vs_live(offline, live)

    assert comparison.ok is False
    assert "browser_extract" in comparison.missing_core_action_types


def test_compare_phase73_offline_vs_live_rejects_missing_live_outcome(tmp_path) -> None:
    offline, live = _paired_traces(tmp_path)
    _write_jsonl(live / "outcome_ledger.jsonl", [])

    comparison = compare_phase73_offline_vs_live(offline, live)

    assert comparison.ok is False
    assert comparison.missing_live_outcomes
