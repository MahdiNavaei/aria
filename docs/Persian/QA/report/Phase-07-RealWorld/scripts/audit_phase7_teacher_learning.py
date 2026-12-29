"""Phase-07 extended audit: teacher traceability + learning retention."""

from __future__ import annotations

import argparse
import asyncio
import json
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any
from uuid import uuid4

from phase7_common import PHASE_DIR, REPO_ROOT, append_jsonl, load_json, write_json


def _parse_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _scenario_paths(run_id: str) -> tuple[Path, Path, Path]:
    run_dir = PHASE_DIR / "artifacts" / "runs" / run_id
    return (
        run_dir / "scenario-01-indeed",
        run_dir / "scenario-02-digikala",
        run_dir / "shared",
    )


async def _run_teacher_mini_pipeline(shared_dir: Path) -> dict[str, Any]:
    from aria.core.teacher_judge.counters import TeacherJudgeCounterRegistry
    from aria.core.teacher_judge.learning import JudgeGatedLearningPipeline, RunIdentity
    from aria.core.teacher_judge.pipeline import TeacherJudgeMiniPipeline
    from aria.core.teacher_judge.policy_flags import PolicyPatchFlagRegistry

    class _Producer:
        def __init__(self) -> None:
            self.messages: list[dict[str, Any]] = []

        async def produce(self, **kwargs):  # noqa: ANN003
            self.messages.append(dict(kwargs))
            return None

    producer = _Producer()
    with TemporaryDirectory(prefix="phase7-tj-audit-") as tmp:
        learning = JudgeGatedLearningPipeline(base_dir=str(Path(tmp) / "learning"), producer=producer)
        pipeline = TeacherJudgeMiniPipeline(
            producer=producer,
            learning_pipeline=learning,
            flag_registry=PolicyPatchFlagRegistry(producer=producer),
            metrics=TeacherJudgeCounterRegistry(producer=producer),
        )
        identity = RunIdentity(
            run_id=f"phase7-tj-{uuid4().hex[:8]}",
            step_id="phase7-step",
            action_id="phase7-action",
            operation_id="phase7-op",
            trace_id=f"phase7-trace-{uuid4().hex[:6]}",
            user_id_hash="phase7-user",
            tenant_id="tenant-default",
            agent_id="brain",
        )
        result = await pipeline.run_high_impact(
            identity=identity,
            task_summary="Phase7 synthetic teacher/judge audit for real-world web automation failure handling",
            current_plan="Inspect failure evidence, propose safe patch, require judge gate",
            recent_steps=[
                {"capability": "web.navigate", "success": False, "error": "anti_bot_status_403"},
                {"capability": "web.navigate", "success": False, "error": "about:blank ssrf guard crash"},
            ],
            decision_context_digest="phase7_teacher_audit_digest",
            mistake_payload={"type": "runtime_failure", "code": "F-CAPTCHA-BLOCK", "surface": "indeed"},
        )

    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "adapter_mode": {"teacher_real_connector_optin": "stub_default_unless_env_override"},
        "mini_pipeline_result": asdict(result),
        "produced_messages": producer.messages,
    }
    write_json(shared_dir / "teacher_mini_pipeline_result.json", payload)
    return payload


def _build_teacher_turn_audit(shared_dir: Path, s1_dir: Path, s2_dir: Path, teacher_payload: dict[str, Any]) -> list[dict[str, Any]]:
    s1_last3 = {"available": False, "reason": "scenario1 artifacts do not persist teacher-agent transcript"}
    s2_last3 = {"available": False, "reason": "scenario2 final_state has no messages/teacher_messages transcript"}
    write_json(shared_dir / "scenario1_last3_messages.json", s1_last3)
    write_json(shared_dir / "scenario2_last3_messages.json", s2_last3)

    rows = [
        {
            "scenario_id": "scenario-01-indeed",
            "attempt_id": "current-run",
            "turn_index": 0,
            "teacher_instruction": "",
            "agent_action": "",
            "dom_grounding_evidence": {"available": False, "reason": "teacher trace gap"},
            "verdict": "Trace Gap",
        },
        {
            "scenario_id": "scenario-02-digikala",
            "attempt_id": "current-run",
            "turn_index": 0,
            "teacher_instruction": "",
            "agent_action": "web.navigate (blocked by policy wall)",
            "dom_grounding_evidence": {"available": False, "reason": "teacher trace gap"},
            "verdict": "Trace Gap",
        },
    ]
    mini = teacher_payload.get("mini_pipeline_result", {}) if isinstance(teacher_payload, dict) else {}
    if isinstance(mini, dict):
        critique = mini.get("teacher_critique", {})
        rows.append(
            {
                "scenario_id": "synthetic-teacher-audit",
                "attempt_id": "mini-pipeline",
                "turn_index": 1,
                "teacher_instruction": json.dumps(critique, ensure_ascii=False)[:2000] if critique else "",
                "agent_action": "synthetic_pipeline",
                "dom_grounding_evidence": {"available": False, "reason": "policy-patch pipeline is not DOM-backed"},
                "verdict": "Synthetic Contract Validation",
            }
        )

    jsonl_path = shared_dir / "teacher_turn_audit.jsonl"
    if jsonl_path.exists():
        jsonl_path.unlink()
    for row in rows:
        append_jsonl(jsonl_path, row)
    return rows


def _audit_learning(run_id: str, s1_dir: Path, s2_dir: Path, shared_dir: Path) -> dict[str, Any]:
    current_s1_manifest = load_json(s1_dir / "runtime" / "scenario1_manifest.json", {}) or {}
    baseline_s1_manifest = load_json(PHASE_DIR / "artifacts" / "scenario-01-indeed" / "runtime" / "scenario1_manifest.json", {}) or {}

    def _sig(m: dict[str, Any]) -> dict[str, Any]:
        return {
            "error": str((m.get("aria_report_summary") or {}).get("error") or ""),
            "rows_written": int(((m.get("jobs_excel_meta") or {}).get("rows_written") or 0)),
            "screenshot_copied": bool((m.get("screenshot_meta") or {}).get("copied")),
        }

    baseline_sig = _sig(baseline_s1_manifest)
    current_sig = _sig(current_s1_manifest)
    s1_same = baseline_sig == current_sig

    runtime_lessons_path = REPO_ROOT / "data" / "llm" / "feedback" / "web_agent_runtime_lessons.jsonl"
    agentic_feedback_path = REPO_ROOT / "data" / "llm" / "feedback" / "web_agentic_feedback.jsonl"
    negative_memory_path = REPO_ROOT / "data" / "llm" / "feedback" / "negative_failure_memory.jsonl"
    runtime_lessons = _parse_jsonl(runtime_lessons_path)
    agentic_feedback = _parse_jsonl(agentic_feedback_path)
    negative_memory = _parse_jsonl(negative_memory_path)
    s2_runtime_events = _parse_jsonl(s2_dir / "runtime" / "agent_learning_events.jsonl")
    s2_instruction = str(s2_runtime_events[-1].get("instruction") or "") if s2_runtime_events else ""
    s2_feedback_hits = [r for r in agentic_feedback[-100:] if s2_instruction and str(r.get("instruction") or "") == s2_instruction]

    detailed = {
        "run_id": run_id,
        "counts": {
            "runtime_lessons": len(runtime_lessons),
            "agentic_feedback": len(agentic_feedback),
            "negative_failure_memory": len(negative_memory),
            "scenario2_runtime_learning_events": len(s2_runtime_events),
            "scenario2_matching_agentic_feedback_tail": len(s2_feedback_hits),
        },
        "files": {
            "runtime_lessons": str(runtime_lessons_path),
            "agentic_feedback": str(agentic_feedback_path),
            "negative_failure_memory": str(negative_memory_path),
            "scenario2_runtime_events": str(s2_dir / "runtime" / "agent_learning_events.jsonl"),
        },
        "scenario1_recurrence": {
            "baseline_signature": baseline_sig,
            "current_signature": current_sig,
            "same_signature_recurred": s1_same,
            "verdict": "No Improvement" if s1_same else "Improved",
            "reason": "Compared prior exploratory Phase-07 Scenario-01 run with current formal run.",
        },
        "scenario2_learning_persistence": {
            "runtime_event_written": bool(s2_runtime_events),
            "feedback_dataset_tail_match": bool(s2_feedback_hits),
            "verdict": "Persisted but improvement not proven" if s2_feedback_hits else "Trace Gap or Not Persisted",
            "sample_feedback_entry": s2_feedback_hits[-1] if s2_feedback_hits else {},
        },
    }
    summary = {
        "error_signature": "phase7_s1_indeed_anti_bot_about_blank_crash",
        "first_seen_attempt": "phase7-baseline-existing",
        "post_feedback_attempts": 1,
        "recurrence_count": 1 if s1_same else 0,
        "improved": False if s1_same else True,
        "evidence_paths": [
            str(s1_dir / "runtime" / "scenario1_manifest.json"),
            str(PHASE_DIR / "artifacts" / "scenario-01-indeed" / "runtime" / "scenario1_manifest.json"),
            str(s2_dir / "runtime" / "agent_learning_events.jsonl"),
            str(agentic_feedback_path),
        ],
        "verdict": "Inconclusive (external block + no controlled repeat for scenario2)",
    }
    write_json(shared_dir / "learning_retention_audit.json", detailed)
    write_json(shared_dir / "learning_effectiveness_summary.json", summary)
    return {"detailed": detailed, "summary": summary}


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase-07 teacher+learning audit")
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    s1_dir, s2_dir, shared_dir = _scenario_paths(args.run_id)
    shared_dir.mkdir(parents=True, exist_ok=True)

    teacher_payload = asyncio.run(_run_teacher_mini_pipeline(shared_dir))
    teacher_rows = _build_teacher_turn_audit(shared_dir, s1_dir, s2_dir, teacher_payload)
    learning_payload = _audit_learning(args.run_id, s1_dir, s2_dir, shared_dir)

    out = {
        "run_id": args.run_id,
        "teacher_turn_rows": len(teacher_rows),
        "teacher_mini_pipeline_path": str(shared_dir / "teacher_mini_pipeline_result.json"),
        "learning_retention_path": str(shared_dir / "learning_retention_audit.json"),
        "learning_summary_path": str(shared_dir / "learning_effectiveness_summary.json"),
        "teacher_trace_gap_scenarios": ["scenario-01-indeed", "scenario-02-digikala"],
    }
    write_json(shared_dir / "teacher_learning_audit_index.json", out)
    print(json.dumps(out, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

