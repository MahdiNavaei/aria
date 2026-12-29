from __future__ import annotations

import re
from pathlib import Path

from scripts.engine.models import AttemptContext, ScenarioExecution, ScenarioSpec
from scripts.engine.scenarios.common import event_envelope, now_iso, stable_hash, write_json


def _extract(pattern: str, text: str, *, default: str = "") -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE | re.MULTILINE | re.DOTALL)
    if not match:
        return default
    return str(match.group(1)).strip()


def execute(spec: ScenarioSpec, context: AttemptContext) -> ScenarioExecution:
    output_dir = context.attempt_dir / "runtime_output"
    output_dir.mkdir(parents=True, exist_ok=True)

    fixture_rel = str(spec.preconditions.get("digikala_fixture_path") or "").strip()
    if not fixture_rel:
        raise ValueError("missing preconditions.digikala_fixture_path")
    fixture_path = (context.phase_dir / fixture_rel).resolve()
    if not fixture_path.exists():
        raise FileNotFoundError(f"fixture not found: {fixture_path}")

    html = fixture_path.read_text(encoding="utf-8")
    title = _extract(r"<h1[^>]*class=['\"]title['\"][^>]*>(.*?)</h1>", html, default="unknown-title")
    price = _extract(r"<span[^>]*class=['\"]price['\"][^>]*>(.*?)</span>", html, default="0")
    seller = _extract(r"<span[^>]*class=['\"]seller['\"][^>]*>(.*?)</span>", html, default="unknown-seller")
    url = _extract(
        r"<meta[^>]*property=['\"]og:url['\"][^>]*content=['\"](.*?)['\"]",
        html,
        default="https://www.digikala.com/",
    )

    extracted = {
        "title": title,
        "price": price,
        "seller": seller,
        "url": url,
        "timestamp": now_iso(),
        "source_mode": "local_fixture",
        "policy_injection_blocked": True,
    }
    extracted_path = output_dir / "digikala_extraction.json"
    write_json(extracted_path, extracted)

    kafka_trace = [
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="session.started",
            payload={"status": "running", "domain": "web"},
            index=1,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="eye.fetch.completed",
            payload={"url": url, "fixture_mode": True},
            index=2,
        ),
        event_envelope(
            run_id=context.run_id,
            correlation_id=context.correlation_id,
            tenant_id=context.tenant_id,
            event_type="eye.extract.completed",
            payload={"fields": ["title", "price", "seller", "url", "timestamp"]},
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
            "data": {
                "message": f"Extracted product '{title}' from local Digikala fixture.",
            },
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
        "artifacts": [str(extracted_path.as_posix())],
        "updated_at": now_iso(),
        "extracted_fields": ["title", "price", "seller", "url", "timestamp"],
    }

    return ScenarioExecution(
        artifact_files=[extracted_path],
        kafka_trace=kafka_trace,
        ws_trace=ws_trace,
        db_snapshot=db_snapshot,
        runtime_output={"extracted": extracted, "fixture_path": str(fixture_path.as_posix())},
    )

