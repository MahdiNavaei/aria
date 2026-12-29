from __future__ import annotations

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.common import event_envelope, now_iso, stable_hash, write_json


def execute(spec: ScenarioSpec, context: AttemptContext) -> ScenarioExecution:
    output_dir = context.attempt_dir / "runtime_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    hitl_payload = {
        "request_id": f"{context.run_id}:hitl-request",
        "requested_action": "send_application",
        "decision": "approve",
        "approved_by": "human.qa.owner",
        "approved_at": now_iso(),
        "idempotency_key": f"approve:{context.run_id}",
    }
    hitl_log_path = output_dir / "hitl_decision.json"
    write_json(hitl_log_path, hitl_payload)

    automation_payload = {
        "step": "submit_application",
        "status": "completed",
        "resumed_after_hitl": True,
        "completed_at": now_iso(),
    }
    automation_path = output_dir / "automation_resume_result.json"
    write_json(automation_path, automation_payload)

    kafka_trace = [
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.started",
            payload={"status": "running", "domain": "job_apply"},
            index=1,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="hitl.pending",
            payload={"request_id": hitl_payload["request_id"], "action": "send_application"},
            index=2,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="human.feedback.received",
            payload={"request_id": hitl_payload["request_id"], "decision": "approve"},
            index=3,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="automation.resumed",
            payload={"step": "submit_application", "status": "completed"},
            index=4,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.ended",
            payload={"status": "completed", "terminal_reason": "approved"},
            index=5,
        ),
    ]
    ws_trace = [
        {
            "event_id": stable_hash({"run": context.run_id, "type": "session.started", "idx": 1})[:16],
            "type": "session.started",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"status": "running"},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "hitl.pending", "idx": 2})[:16],
            "type": "hitl.pending",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"request_id": hitl_payload["request_id"]},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "human.feedback.received", "idx": 3})[:16],
            "type": "human.feedback.received",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"request_id": hitl_payload["request_id"], "decision": "approve"},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "assistant.message", "idx": 4})[:16],
            "type": "assistant.message",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"message": "HITL approved. Automation resumed and completed."},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "session.ended", "idx": 5})[:16],
            "type": "session.ended",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"status": "completed", "terminal_reason": "approved"},
        },
    ]
    db_snapshot = {
        "run_id": context.run_id,
        "tenant_id": context.tenant_id,
        "status": "completed",
        "terminal_reason": "approved",
        "artifacts": [str(hitl_log_path.as_posix()), str(automation_path.as_posix())],
        "updated_at": now_iso(),
        "hitl_request_id": hitl_payload["request_id"],
        "hitl_decision": "approve",
    }

    return ScenarioExecution(
        artifact_files=[hitl_log_path, automation_path],
        kafka_trace=kafka_trace,
        ws_trace=ws_trace,
        db_snapshot=db_snapshot,
        runtime_output={"hitl": hitl_payload, "automation": automation_payload},
    )

