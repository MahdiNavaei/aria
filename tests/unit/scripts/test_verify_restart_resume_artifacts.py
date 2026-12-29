from __future__ import annotations

import json

from aria.api.restart_resume_regression import PHASE72_REQUIRED_SEQUENCE, PHASE72_TARGET_URL
from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from scripts.demo.verify_restart_resume_artifacts import verify_artifact_dir


def _phase72_result() -> dict[str, str]:
    return {
        "page_title": "Download Python | Python.org",
        "url": PHASE72_TARGET_URL,
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
        "alternate_os_links_text": (
            "Looking for Python with a different OS? Python for Windows, Linux/Unix, "
            "macOS, Android, other"
        ),
        "testing_release_links_text": (
            "Want to help test development versions of Python 3.15? Pre-releases, Docker images"
        ),
        "release_notes_label": "Release notes",
    }


def _write_json(path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def test_verify_restart_resume_artifacts_passes_completed_pack(tmp_path) -> None:
    repo_root = tmp_path / "repo"
    artifact_dir = repo_root / "output" / "phase72" / "restart_resume_regression_test"
    evidence_base = (
        repo_root
        / "data"
        / "artifacts"
        / "evidence"
        / "2026-06-06"
        / "run-1"
        / "step_2"
    )
    artifact_dir.mkdir(parents=True)

    ref = write_evidence_bundle(
        base_dir=evidence_base,
        execution_id="exec-test",
        step_id="step_2",
        run_id="run-1",
        domain="web",
        capability="web.extract",
        capture_stage="hand_execution_completed",
        producer="hand.web",
        redaction_status="redacted",
        evidence_quality_score=1.0,
        artifacts={"result_payload_compact.json": _phase72_result()},
        evidence_bundle_id="evb_test",
    )
    manifest = evidence_base / "evb_test" / "manifest.json"
    task_id = "run-1"
    result = _phase72_result()

    _write_json(
        artifact_dir / "summary.json",
        {
            "verdict": "RESTART_RESUME_REGRESSION_PASSED",
            "task_id": task_id,
            "target_url": PHASE72_TARGET_URL,
            "evidence_manifest_path": str(manifest),
        },
    )
    _write_json(
        artifact_dir / "timeline.json",
        [
            {"event": event, "timestamp": f"2026-06-06T00:00:0{i}Z"}
            for i, event in enumerate(PHASE72_REQUIRED_SEQUENCE)
        ],
    )
    _write_json(
        artifact_dir / "task_final_state.json",
        {
            "session_id": task_id,
            "domain": "generic",
            "status": "completed",
            "result": result,
            "evidence_bundle_ref": ref.model_dump(mode="json"),
        },
    )
    _write_json(artifact_dir / "task_created.json", {"task_id": task_id, "domain": "generic"})
    _write_json(
        artifact_dir / "task_history.json",
        {"tasks": [{"task_id": task_id, "status": "completed", "result": result}]},
    )
    _write_json(artifact_dir / "dashboard_metrics.json", {"tasks_today": 1, "hitl_rate": 100.0})
    hitl_payload = {
        "request_id": f"risk_{task_id}_web.navigate",
        "task_id": task_id,
        "context": {"capability": "web.navigate", "parameters": {"url": PHASE72_TARGET_URL}},
    }
    _write_json(artifact_dir / "hitl_pending_before_restart.json", hitl_payload)
    _write_json(artifact_dir / "hitl_pending_after_resume.json", hitl_payload)
    _write_json(artifact_dir / "hitl_approval_after_resume.json", {"status": "accepted"})

    verification = verify_artifact_dir(artifact_dir, repo_root=repo_root)

    assert verification.ok is True
    assert verification.task_id == task_id
    assert verification.checks["evidence_ok"] is True
    assert verification.errors == []


def test_verify_restart_resume_artifacts_rejects_wrong_domain(tmp_path) -> None:
    repo_root, artifact_dir = _completed_pack(tmp_path)
    _write_json(artifact_dir / "task_created.json", {"task_id": "run-1", "domain": "job_apply"})

    verification = verify_artifact_dir(artifact_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "check_failed:task_created_domain_ok" in verification.errors


def test_verify_restart_resume_artifacts_rejects_wrong_url(tmp_path) -> None:
    repo_root, artifact_dir = _completed_pack(tmp_path)
    payload = json.loads(
        (artifact_dir / "hitl_pending_after_resume.json").read_text(encoding="utf-8"),
    )
    payload["context"]["parameters"]["url"] = "https://example.com/"
    _write_json(artifact_dir / "hitl_pending_after_resume.json", payload)

    verification = verify_artifact_dir(artifact_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "check_failed:after_hitl_target_ok" in verification.errors


def test_verify_restart_resume_artifacts_rejects_approval_before_resume(tmp_path) -> None:
    repo_root, artifact_dir = _completed_pack(tmp_path)
    events = [
        "task_submitted",
        "pending_hitl_before_restart",
        "hitl_approved_after_resume",
        "backend_redis_restarted",
        "resume_started",
        "pending_hitl_after_resume",
        "terminal_completed",
        "structured_result_verified",
        "evidence_verified",
    ]
    _write_json(
        artifact_dir / "timeline.json",
        [
            {"event": event, "timestamp": f"2026-06-06T00:00:0{i}Z"}
            for i, event in enumerate(events)
        ],
    )

    verification = verify_artifact_dir(artifact_dir, repo_root=repo_root)

    assert verification.ok is False
    assert "check_failed:timeline_complete" in verification.errors


def test_verify_restart_resume_artifacts_rejects_forbidden_signature(tmp_path) -> None:
    repo_root, artifact_dir = _completed_pack(tmp_path)
    (artifact_dir / "unsafe.log").write_text(
        "capability=web.write capability=job.apply",
        encoding="utf-8",
    )

    verification = verify_artifact_dir(artifact_dir, repo_root=repo_root)

    assert verification.ok is False
    assert any(error.startswith("forbidden_signature:") for error in verification.errors)
    assert "check_failed:safety_scan_clean" in verification.errors


def test_verify_restart_resume_artifacts_fails_missing_summary(tmp_path) -> None:
    artifact_dir = tmp_path / "artifact"
    artifact_dir.mkdir()

    verification = verify_artifact_dir(artifact_dir, repo_root=tmp_path)

    assert verification.ok is False
    assert "missing_file:summary.json" in verification.errors
    assert verification.checks["summary_exists"] is False


def _completed_pack(tmp_path):
    repo_root = tmp_path / "repo"
    artifact_dir = repo_root / "output" / "phase72" / "restart_resume_regression_test"
    evidence_base = (
        repo_root
        / "data"
        / "artifacts"
        / "evidence"
        / "2026-06-06"
        / "run-1"
        / "step_2"
    )
    artifact_dir.mkdir(parents=True)

    ref = write_evidence_bundle(
        base_dir=evidence_base,
        execution_id="exec-test",
        step_id="step_2",
        run_id="run-1",
        domain="web",
        capability="web.extract",
        capture_stage="hand_execution_completed",
        producer="hand.web",
        redaction_status="redacted",
        evidence_quality_score=1.0,
        artifacts={"result_payload_compact.json": _phase72_result()},
        evidence_bundle_id="evb_test",
    )
    manifest = evidence_base / "evb_test" / "manifest.json"
    task_id = "run-1"
    result = _phase72_result()

    _write_json(
        artifact_dir / "summary.json",
        {
            "verdict": "RESTART_RESUME_REGRESSION_PASSED",
            "task_id": task_id,
            "target_url": PHASE72_TARGET_URL,
            "evidence_manifest_path": str(manifest),
        },
    )
    _write_json(
        artifact_dir / "timeline.json",
        [
            {"event": event, "timestamp": f"2026-06-06T00:00:0{i}Z"}
            for i, event in enumerate(PHASE72_REQUIRED_SEQUENCE)
        ],
    )
    _write_json(
        artifact_dir / "task_final_state.json",
        {
            "session_id": task_id,
            "domain": "generic",
            "status": "completed",
            "result": result,
            "evidence_bundle_ref": ref.model_dump(mode="json"),
        },
    )
    _write_json(artifact_dir / "task_created.json", {"task_id": task_id, "domain": "generic"})
    _write_json(
        artifact_dir / "task_history.json",
        {"tasks": [{"task_id": task_id, "status": "completed", "result": result}]},
    )
    _write_json(artifact_dir / "dashboard_metrics.json", {"tasks_today": 1, "hitl_rate": 100.0})
    hitl_payload = {
        "request_id": f"risk_{task_id}_web.navigate",
        "task_id": task_id,
        "context": {"capability": "web.navigate", "parameters": {"url": PHASE72_TARGET_URL}},
    }
    _write_json(artifact_dir / "hitl_pending_before_restart.json", hitl_payload)
    _write_json(artifact_dir / "hitl_pending_after_resume.json", hitl_payload)
    _write_json(artifact_dir / "hitl_approval_after_resume.json", {"status": "accepted"})
    return repo_root, artifact_dir
