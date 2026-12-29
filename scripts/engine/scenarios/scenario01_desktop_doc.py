from __future__ import annotations

import hashlib

from docx import Document

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.common import event_envelope, now_iso, stable_hash, write_json


def execute(spec: ScenarioSpec, context: AttemptContext) -> ScenarioExecution:
    output_dir = context.attempt_dir / "runtime_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    doc_path = output_dir / "word_bilingual_story.docx"
    lines_fa = [
        "قورباغه بازیگوش کنار برکه بزرگ می‌پرید.",
        "او هر روز دنبال ماجراجویی تازه بود.",
        "یک مگس احمق دور سرش می‌چرخید.",
        "مگس فکر می‌کرد از همه باهوش‌تر است.",
        "قورباغه گفت بیا مسابقه فکر کنیم.",
        "مگس بدون فکر قبول کرد.",
        "قورباغه با یک سوال ساده حریف را گیج کرد.",
        "مگس اشتباه کرد و روی آب افتاد.",
        "قورباغه او را نجات داد تا درس بگیرد.",
        "آن دو دوست شدند و باهوش‌تر زندگی کردند.",
    ]
    lines_en = [
        "The playful frog jumped near the big pond.",
        "Every day, he looked for a new adventure.",
        "A silly fly kept circling around him.",
        "The fly thought it was smarter than everyone.",
        "The frog said, let's race in thinking.",
        "The fly agreed without thinking.",
        "With one simple question, the frog confused the rival.",
        "The fly made a mistake and fell onto the water.",
        "The frog saved the fly so it could learn.",
        "They became friends and lived wiser after that.",
    ]
    document = Document()
    document.add_heading("Frog & Fly Story", level=1)
    for line in lines_fa:
        document.add_paragraph(line)
    document.add_paragraph("--- English Translation ---")
    for line in lines_en:
        document.add_paragraph(line)
    document.save(doc_path)

    manifest = {
        "scenario_id": spec.scenario_id,
        "run_id": context.run_id,
        "artifact_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "line_count": len(lines_fa) + len(lines_en),
        "language_blocks": ["fa", "en"],
        "sha256": hashlib.sha256(doc_path.read_bytes()).hexdigest(),
        "generated_at": now_iso(),
    }
    manifest_path = output_dir / "artifact_manifest.json"
    write_json(manifest_path, manifest)

    kafka_trace = [
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.started",
            payload={"status": "running", "domain": "desktop"},
            index=1,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="hand.execution.started",
            payload={"tool": "hand.desktop", "operation": "docx.write"},
            index=2,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="artifact.created",
            payload={"path": str(doc_path.as_posix()), "kind": "docx"},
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
            "data": {"message": "Desktop document generated successfully."},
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
        "artifacts": [str(doc_path.as_posix()), str(manifest_path.as_posix())],
        "updated_at": now_iso(),
    }

    return ScenarioExecution(
        artifact_files=[doc_path, manifest_path],
        kafka_trace=kafka_trace,
        ws_trace=ws_trace,
        db_snapshot=db_snapshot,
        runtime_output={"artifact_manifest": manifest},
    )
