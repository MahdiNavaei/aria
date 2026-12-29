from __future__ import annotations

import json

from aria.api.restart_resume_regression import PHASE72_REQUIRED_SEQUENCE, PHASE72_TARGET_URL
from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from scripts.demo.build_phase72_learning_trace import (
    LOCKED_PHASE72_TASK_ID,
    build_learning_trace_from_phase72,
)
from scripts.demo.verify_learning_trace import verify_learning_trace_dir


def _write_json(path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _phase72_result() -> dict[str, object]:
    return {
        "page_title": "Download Python | Python.org",
        "url": PHASE72_TARGET_URL,
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
        "alternate_os_links_text": "Looking for Python with a different OS?",
        "testing_release_links_text": "Want to help test development versions of Python 3.15?",
        "release_notes_label": "Release notes",
        "policy_evaluation": {"decision": "allow", "reason_code": "allow_default"},
        "redirect_chain": ["about:blank", PHASE72_TARGET_URL],
    }


def _phase72_pack(tmp_path):
    repo_root = tmp_path / "repo"
    artifact_dir = repo_root / "output" / "phase72" / "restart_resume_regression_14050316_041020"
    evidence_base = (
        repo_root
        / "data"
        / "artifacts"
        / "evidence"
        / "2026-06-06"
        / LOCKED_PHASE72_TASK_ID
        / "step_2"
    )
    artifact_dir.mkdir(parents=True)
    result = _phase72_result()
    ref = write_evidence_bundle(
        base_dir=evidence_base,
        execution_id="exec-test",
        step_id="step_2",
        run_id=LOCKED_PHASE72_TASK_ID,
        domain="web",
        capability="web.extract",
        capture_stage="hand_execution_completed",
        producer="hand.web",
        redaction_status="redacted",
        evidence_quality_score=1.0,
        artifacts={"result_payload_compact.json": result},
        evidence_bundle_id="evb_test",
    )
    manifest = evidence_base / "evb_test" / "manifest.json"
    timeline = [
        {"event": event, "timestamp": f"2026-06-06T00:00:{i:02d}Z"}
        for i, event in enumerate(PHASE72_REQUIRED_SEQUENCE)
    ]
    hitl_payload = {
        "request_id": f"risk_{LOCKED_PHASE72_TASK_ID}_web.navigate",
        "reason": "risk_confirmation_required",
        "risk_level": "medium",
        "task_id": LOCKED_PHASE72_TASK_ID,
        "context": {"capability": "web.navigate", "parameters": {"url": PHASE72_TARGET_URL}},
    }
    _write_json(
        artifact_dir / "summary.json",
        {
            "verdict": "RESTART_RESUME_REGRESSION_PASSED",
            "task_id": LOCKED_PHASE72_TASK_ID,
            "target_url": PHASE72_TARGET_URL,
            "evidence_manifest_path": str(manifest),
        },
    )
    _write_json(artifact_dir / "timeline.json", timeline)
    _write_json(
        artifact_dir / "task_final_state.json",
        {
            "session_id": LOCKED_PHASE72_TASK_ID,
            "domain": "generic",
            "status": "completed",
            "result": result,
            "evidence_bundle_ref": ref.model_dump(mode="json"),
        },
    )
    _write_json(
        artifact_dir / "task_history.json",
        {"tasks": [{"task_id": LOCKED_PHASE72_TASK_ID, "status": "completed"}]},
    )
    _write_json(
        artifact_dir / "dashboard_metrics.json",
        {"tasks_today": 1, "success_rate": 100.0, "hitl_rate": 100.0},
    )
    _write_json(
        artifact_dir / "task_created.json", {"task_id": LOCKED_PHASE72_TASK_ID, "domain": "generic"}
    )
    _write_json(artifact_dir / "hitl_pending_before_restart.json", hitl_payload)
    _write_json(artifact_dir / "hitl_pending_after_resume.json", hitl_payload)
    _write_json(
        artifact_dir / "hitl_approval_after_resume.json",
        {"status": "accepted", "action": "approve"},
    )
    _write_json(artifact_dir / "resume_response.json", {"status": "resume_started"})
    (artifact_dir / "controlled_goal.txt").write_text(
        "Controlled read-only extraction", encoding="utf-8"
    )
    (artifact_dir / "redis_ping_after_restart.log").write_text("PONG", encoding="utf-8")
    (artifact_dir / "backend_stdout.log").write_text(
        "Confirmation gate satisfied auto_approve=False automation_mode=False\n",
        encoding="utf-8",
    )
    _write_json(
        artifact_dir / "phase72_validation.json",
        {
            "evidence_manifest_path": str(manifest),
            "evidence_validation": {"ok": True, "missing": [], "hash_mismatches": []},
            "order_validation": {"ok": True, "missing": [], "warnings": []},
            "result_validation": {"ok": True, "missing": [], "warnings": []},
            "safety_scan": {"ok": True, "findings": []},
        },
    )
    _write_json(
        artifact_dir / "offline_verification.json",
        {
            "ok": True,
            "task_id": LOCKED_PHASE72_TASK_ID,
            "checks": {
                "evidence_ok": True,
                "structured_fields_ok": True,
                "safety_scan_clean": True,
            },
            "errors": [],
            "warnings": [],
        },
    )
    return repo_root, artifact_dir


def test_build_learning_trace_from_phase72_outputs_verifiable_ledgers(tmp_path) -> None:
    repo_root, artifact_dir = _phase72_pack(tmp_path)
    output_dir = repo_root / "output" / "phase73" / "learning_trace_test"

    result = build_learning_trace_from_phase72(
        artifact_dir, output_dir=output_dir, repo_root=repo_root
    )

    assert result.ok is True
    assert result.task_id == LOCKED_PHASE72_TASK_ID
    assert result.action_count == 10
    assert result.outcome_count == 10
    assert result.candidate_count >= 4
    assert (output_dir / "action_ledger.jsonl").exists()
    assert (output_dir / "outcome_ledger.jsonl").exists()
    assert (output_dir / "learning_candidates.json").exists()

    verification = verify_learning_trace_dir(output_dir, repo_root=repo_root)

    assert verification.ok is True
    assert verification.errors == []
