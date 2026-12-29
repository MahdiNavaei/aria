from __future__ import annotations

import json

from scripts.demo.verify_phase72_frontend_task_view_proof import (
    FRONTEND_TASK_VIEW_URL,
    LOCKED_TASK_ID,
    verify_frontend_proof_dir,
)


def _write_json(path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _proof_pack(tmp_path):
    proof_dir = tmp_path / "frontend_task_view_proof_test"
    proof_dir.mkdir()
    metadata = {
        "proof_schema_version": "phase72.frontend_task_view_proof.v1",
        "locked_task_id": LOCKED_TASK_ID,
        "locked_run_root": (
            "D:/Projects/ARIA/output/phase72/"
            "restart_resume_regression_14050316_041020"
        ),
        "frontend_url": "http://127.0.0.1:5173",
        "backend_url": "http://127.0.0.1:8000",
        "task_view_url": FRONTEND_TASK_VIEW_URL,
        "claims_new_task_execution": False,
        "claims_hitl_approval": False,
        "claims_restart_resume_execution": False,
    }
    manifest = {
        "proof_schema_version": "phase72.frontend_task_view_proof.manifest.v1",
        "locked_task_id": LOCKED_TASK_ID,
        "locked_run_root": metadata["locked_run_root"],
        "task_view_url": FRONTEND_TASK_VIEW_URL,
        "files": [
            "proof_metadata.json",
            "task_state_snapshot.json",
            "dashboard_metrics_snapshot.json",
            "manual_screenshot_checklist.md",
            "artifact_manifest.json",
        ],
    }
    _write_json(proof_dir / "proof_metadata.json", metadata)
    _write_json(proof_dir / "artifact_manifest.json", manifest)
    _write_json(proof_dir / "task_state_snapshot.json", {"status": "completed"})
    _write_json(proof_dir / "dashboard_metrics_snapshot.json", {"tasks_today": 2})
    (proof_dir / "manual_screenshot_checklist.md").write_text(
        "Manual screenshots are required after browser reload.",
        encoding="utf-8",
    )
    return proof_dir


def test_verify_frontend_proof_pack_accepts_manual_placeholder(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is True
    assert verification.task_id == LOCKED_TASK_ID
    assert verification.checks["screenshot_or_manual_placeholder"] is True
    assert "manual_screenshot_missing:task_view_after_reload.png" in verification.warnings


def test_verify_frontend_proof_pack_rejects_wrong_task_id(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    metadata = json.loads((proof_dir / "proof_metadata.json").read_text(encoding="utf-8"))
    metadata["locked_task_id"] = "wrong-task"
    _write_json(proof_dir / "proof_metadata.json", metadata)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "check_failed:task_id_ok" in verification.errors


def test_verify_frontend_proof_pack_rejects_missing_metadata(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    (proof_dir / "proof_metadata.json").unlink()

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "missing_file:proof_metadata.json" in verification.errors
    assert "check_failed:metadata_exists" in verification.errors


def test_verify_frontend_proof_pack_rejects_missing_frontend_url(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    metadata = json.loads((proof_dir / "proof_metadata.json").read_text(encoding="utf-8"))
    metadata["task_view_url"] = ""
    _write_json(proof_dir / "proof_metadata.json", metadata)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "check_failed:frontend_task_view_url_ok" in verification.errors


def test_verify_frontend_proof_pack_rejects_live_execution_claim(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    metadata = json.loads((proof_dir / "proof_metadata.json").read_text(encoding="utf-8"))
    metadata["claims_restart_resume_execution"] = True
    _write_json(proof_dir / "proof_metadata.json", metadata)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "forbidden_claim_true:claims_restart_resume_execution" in verification.errors


def test_verify_frontend_proof_pack_rejects_new_task_claim(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    metadata = json.loads((proof_dir / "proof_metadata.json").read_text(encoding="utf-8"))
    metadata["claims_new_task_execution"] = True
    _write_json(proof_dir / "proof_metadata.json", metadata)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "forbidden_claim_true:claims_new_task_execution" in verification.errors


def test_verify_frontend_proof_pack_rejects_hitl_approval_claim(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    metadata = json.loads((proof_dir / "proof_metadata.json").read_text(encoding="utf-8"))
    metadata["claims_hitl_approval"] = True
    _write_json(proof_dir / "proof_metadata.json", metadata)

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "forbidden_claim_true:claims_hitl_approval" in verification.errors


def test_verify_frontend_proof_pack_rejects_missing_completed_task(tmp_path) -> None:
    proof_dir = _proof_pack(tmp_path)
    _write_json(proof_dir / "task_state_snapshot.json", {"status": "running"})

    verification = verify_frontend_proof_dir(proof_dir)

    assert verification.ok is False
    assert "check_failed:completed_task_snapshot" in verification.errors
