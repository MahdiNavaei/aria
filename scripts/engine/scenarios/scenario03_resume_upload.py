from __future__ import annotations

from docx import Document

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.common import event_envelope, now_iso, stable_hash, write_json


def execute(spec: ScenarioSpec, context: AttemptContext) -> ScenarioExecution:
    output_dir = context.attempt_dir / "runtime_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    resume_docx = output_dir / "resume-uploaded.docx"
    document = Document()
    document.add_heading("Sample Resume", level=1)
    document.add_paragraph("Name: Sara Rahimi")
    document.add_paragraph("Email: sara@example.com")
    document.add_paragraph("Skills: Python, FastAPI, Kafka, Redis, PostgreSQL")
    document.add_paragraph("Experience: 5 years backend engineering")
    document.save(resume_docx)

    extraction = {
        "name": "Sara Rahimi",
        "email": "sara@example.com",
        "skills": ["Python", "FastAPI", "Kafka", "Redis", "PostgreSQL"],
        "years_experience": 5,
        "source_artifact": str(resume_docx.as_posix()),
        "parsed_at": now_iso(),
    }
    extraction_path = output_dir / "resume_extraction.json"
    write_json(extraction_path, extraction)

    kafka_trace = [
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.started",
            payload={"status": "running", "domain": "resume"},
            index=1,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="artifact.uploaded",
            payload={"artifact_path": str(resume_docx.as_posix())},
            index=2,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="resume.parsed",
            payload={"fields": ["name", "email", "skills", "years_experience"]},
            index=3,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.ended",
            payload={"status": "completed", "terminal_reason": "completed"},
            index=4,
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
            "event_id": stable_hash({"run": context.run_id, "type": "assistant.message", "idx": 2})[:16],
            "type": "assistant.message",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"message": "Resume parsed and structured output generated."},
        },
        {
            "event_id": stable_hash({"run": context.run_id, "type": "session.ended", "idx": 3})[:16],
            "type": "session.ended",
            "run_id": context.run_id,
            "timestamp": now_iso(),
            "data": {"status": "completed", "terminal_reason": "completed"},
        },
    ]
    db_snapshot = {
        "run_id": context.run_id,
        "tenant_id": context.tenant_id,
        "status": "completed",
        "terminal_reason": "completed",
        "artifacts": [str(resume_docx.as_posix()), str(extraction_path.as_posix())],
        "updated_at": now_iso(),
        "resume_fields_count": len(extraction),
    }

    return ScenarioExecution(
        artifact_files=[resume_docx, extraction_path],
        kafka_trace=kafka_trace,
        ws_trace=ws_trace,
        db_snapshot=db_snapshot,
        runtime_output={"resume_extraction": extraction},
    )

