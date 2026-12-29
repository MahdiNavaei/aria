from __future__ import annotations

import json

from aria.core.learning.action_outcome_ledger import (
    ACTION_SCHEMA_VERSION,
    OUTCOME_SCHEMA_VERSION,
    ActionOutcomeLedgerWriter,
    artifact_ref,
    emit_hand_execution_shadow,
)
from aria.core.schemas.execution import CapabilityCall, ExecutionContext, ExecutionResult


def _load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _load_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_action_outcome_ledger_writes_append_only_records_and_manifest(tmp_path) -> None:
    trace_dir = tmp_path / "ledger"
    evidence = tmp_path / "evidence.json"
    evidence.write_text("{}", encoding="utf-8")
    writer = ActionOutcomeLedgerWriter(task_id="task-1", trace_dir=trace_dir)

    action, outcome = writer.append_action_outcome(
        action_kwargs={
            "step_id": "step_1",
            "actor_component": "hand.executor",
            "capability": "web.extract",
            "action_type": "browser_extract",
            "input_summary": "Read-only extract.",
            "normalized_parameters": {"mode": "title"},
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

    actions = _load_jsonl(trace_dir / "action_ledger.jsonl")
    outcomes = _load_jsonl(trace_dir / "outcome_ledger.jsonl")
    summary = _load_json(trace_dir / "summary.json")
    manifest = _load_json(trace_dir / "manifest.json")

    assert action["schema_version"] == ACTION_SCHEMA_VERSION
    assert outcome["schema_version"] == OUTCOME_SCHEMA_VERSION
    assert actions[0]["ledger_sequence"] == 1
    assert outcomes[0]["action_id"] == actions[0]["action_id"]
    assert summary["action_count"] == 1
    assert summary["outcome_count"] == 1
    assert summary["runtime_behavior_changed"] is False
    assert "action_ledger.jsonl" in manifest["files"]


def test_emit_hand_execution_shadow_maps_web_capability_to_action_and_outcome(tmp_path) -> None:
    call = CapabilityCall(
        capability="web.navigate",
        parameters={"url": "https://www.python.org/downloads/"},
        context=ExecutionContext(
            trace_id="trace-1",
            step_id="step_1",
            session_id="task-hand",
            domain="generic",
        ),
    )
    result = ExecutionResult(
        call_id=call.call_id,
        success=True,
        status="completed",
        result={"url": "https://www.python.org/downloads/"},
    )
    result.mark_completed(success=True)

    emitted = emit_hand_execution_shadow(call=call, result=result, trace_dir=tmp_path / "hand")

    assert emitted.ok is True
    actions = _load_jsonl(tmp_path / "hand" / "action_ledger.jsonl")
    outcomes = _load_jsonl(tmp_path / "hand" / "outcome_ledger.jsonl")
    assert actions[0]["action_type"] == "browser_navigate"
    assert actions[0]["status"] == "executed"
    assert outcomes[0]["success"] is True
