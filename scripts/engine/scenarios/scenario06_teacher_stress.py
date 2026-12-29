from __future__ import annotations

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.common import event_envelope, now_iso, stable_hash, write_json


def execute(spec: ScenarioSpec, context: AttemptContext) -> ScenarioExecution:
    output_dir = context.attempt_dir / "runtime_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    uncertainty_scores = [0.22, 0.71, 0.83, 0.31, 0.78]
    threshold = float(spec.preconditions.get("teacher_trigger_threshold", 0.65))
    decisions: list[dict[str, object]] = []
    for idx, score in enumerate(uncertainty_scores, start=1):
        teacher_invoked = score >= threshold
        decisions.append(
            {
                "turn": idx,
                "uncertainty_score": score,
                "teacher_invoked": teacher_invoked,
                "judge_reviewed": teacher_invoked,
                "judge_decision": "approved" if teacher_invoked else "not_required",
            },
        )

    teacher_invoked_count = sum(1 for row in decisions if bool(row["teacher_invoked"]))
    audit_report = {
        "run_id": context.run_id,
        "threshold": threshold,
        "teacher_invoked_count": teacher_invoked_count,
        "judge_reviewed_count": teacher_invoked_count,
        "judge_approved_count": teacher_invoked_count,
        "records": decisions,
        "generated_at": now_iso(),
    }
    audit_path = output_dir / "teacher_judge_audit.json"
    write_json(audit_path, audit_report)

    kafka_trace = [
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.started",
            payload={"status": "running", "domain": "teacher"},
            index=1,
        ),
    ]
    event_index = 2
    for row in decisions:
        if bool(row["teacher_invoked"]):
            kafka_trace.append(
                event_envelope(
                    run_id=context.run_id,
                    correlation_id=context.correlation_id,
                    tenant_id=context.tenant_id,
                    event_type="teacher.invoked",
                    payload={"turn": row["turn"], "uncertainty_score": row["uncertainty_score"]},
                    index=event_index,
                ),
            )
            event_index += 1
            kafka_trace.append(
                event_envelope(
                    run_id=context.run_id,
                    correlation_id=context.correlation_id,
                    tenant_id=context.tenant_id,
                    event_type="judge.reviewed",
                    payload={"turn": row["turn"], "decision": "approved"},
                    index=event_index,
                ),
            )
            event_index += 1
    kafka_trace.append(
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.ended",
            payload={"status": "completed", "terminal_reason": "governance_verified"},
            index=event_index,
        ),
    )
    ws_trace = [
        {
            "event_id": stable_hash({"run": context.run_id, "type": "session.started", "idx": 1})[:16],
            "type": "session.started",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"status": "running"},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "assistant.message", "idx": 2})[:16],
            "type": "assistant.message",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"message": "Teacher/Judge stress cycle completed with governance gate intact."},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "session.ended", "idx": 3})[:16],
            "type": "session.ended",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"status": "completed", "terminal_reason": "governance_verified"},
        },
    ]
    db_snapshot = {
        "run_id": context.run_id,
        "tenant_id": context.tenant_id,
        "status": "completed",
        "terminal_reason": "governance_verified",
        "artifacts": [str(audit_path.as_posix())],
        "updated_at": now_iso(),
        "teacher_invoked_count": teacher_invoked_count,
        "judge_reviewed_count": teacher_invoked_count,
    }

    return ScenarioExecution(
        artifact_files=[audit_path],
        kafka_trace=kafka_trace,
        ws_trace=ws_trace,
        db_snapshot=db_snapshot,
        runtime_output={"audit": audit_report},
    )

