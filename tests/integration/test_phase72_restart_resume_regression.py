from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from aria.api.restart_resume_regression import (
    PHASE72_CONTROLLED_GOAL,
    PHASE72_TARGET_URL,
    evidence_manifest_path_from_ref,
    scan_forbidden_phase72_signatures,
    validate_phase72_structured_result,
    validate_restart_resume_event_sequence,
    verify_phase72_evidence_manifest,
)
from aria.api.routes import metrics as metrics_module
from aria.api.routes import tasks as tasks_routes
from aria.core.artifacts.evidence_bundle import write_evidence_bundle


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
            "Want to help test development versions of Python 3.15? Pre-releases, "
            "Docker images"
        ),
        "release_notes_label": "Release notes",
    }


def test_phase72_structured_result_and_evidence_contract(tmp_path) -> None:
    evidence_date = datetime.now(UTC).date().isoformat()
    base_dir = tmp_path / "data" / "artifacts" / "evidence" / evidence_date / "phase72" / "step_2"
    ref = write_evidence_bundle(
        base_dir=base_dir,
        execution_id="phase72-execution",
        step_id="step_2",
        run_id="phase72",
        domain="generic",
        capability="web.extract",
        capture_stage="after_extract",
        producer="phase72_regression",
        redaction_status="redacted",
        evidence_quality_score=1.0,
        artifacts={"result_payload_compact.json": _phase72_result()},
        evidence_bundle_id="evb_phase72",
    )

    result = validate_phase72_structured_result(_phase72_result())
    assert result.ok is True
    assert result.missing == ()

    manifest_path = evidence_manifest_path_from_ref(
        ref.model_dump(mode="json"),
        base_dir=tmp_path / "data" / "artifacts" / "evidence",
    )
    verification = verify_phase72_evidence_manifest(manifest_path)
    assert verification["ok"] is True
    assert verification["checked_count"] == 1

    payload_path = manifest_path.parent / "result_payload_compact.json"
    payload_path.write_text(json.dumps({"tampered": True}), encoding="utf-8")
    failed_verification = verify_phase72_evidence_manifest(manifest_path)
    assert failed_verification["ok"] is False
    assert failed_verification["hash_mismatches"] == ["result_payload_compact.json"]


def test_phase72_restart_resume_ordering_rejects_approval_before_resume() -> None:
    failed_phase71_order = [
        "task_submitted",
        "pending_hitl_before_restart",
        "hitl_approved_before_resume",
        "backend_redis_restarted",
        "resume_started",
        "pending_hitl_after_resume",
        "terminal_completed",
        "structured_result_verified",
        "evidence_verified",
    ]

    failed = validate_restart_resume_event_sequence(failed_phase71_order)
    assert failed.ok is False
    assert "hitl_approved_after_resume" in failed.missing

    corrected_phase72_order = [
        "task_submitted",
        "pending_hitl_before_restart",
        "backend_redis_restarted",
        "resume_started",
        "pending_hitl_after_resume",
        "hitl_approved_after_resume",
        "terminal_completed",
        "structured_result_verified",
        "evidence_verified",
    ]
    corrected = validate_restart_resume_event_sequence(corrected_phase72_order)
    assert corrected.ok is True
    assert corrected.missing == ()


@pytest.mark.asyncio
async def test_phase72_resume_endpoint_does_not_treat_pre_resume_approval_as_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_states: list[tuple[str, dict]] = []
    spawned: list[str] = []

    async def _fake_set_flag(session_id: str, flag: str, *, value: bool) -> None:
        assert session_id == "phase72-preapproved"
        assert flag == "pause"
        assert value is False

    async def _fake_read_task_state(session_id: str) -> dict:
        assert session_id == "phase72-preapproved"
        return {
            "status": "blocked",
            "goal": PHASE72_CONTROLLED_GOAL,
            "domain": "generic",
            "user_id": "default",
            "hitl_pending": False,
            "hitl_response": "approve",
        }

    async def _fake_store_task_state(session_id: str, state: dict) -> None:
        captured_states.append((session_id, dict(state)))

    def _fake_spawn(coro, *, name: str):
        spawned.append(name)
        coro.close()

    monkeypatch.setattr(tasks_routes, "_set_flag", _fake_set_flag)
    monkeypatch.setattr(tasks_routes, "_read_task_state", _fake_read_task_state)
    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "_spawn_background_task", _fake_spawn)

    response = await tasks_routes.resume_task("phase72-preapproved")

    assert response == {"status": "resume_started"}
    assert captured_states[-1][1]["restart_resume_in_progress"] is True
    assert "restart_resume_requested_at" in captured_states[-1][1]
    assert spawned == ["brain_resume:phase72-preapproved"]
    assert captured_states[-1][1].get("status") is None
    assert captured_states[-1][1].get("result") is None


@pytest.mark.asyncio
async def test_phase72_task_history_metrics_survive_store_rehydration(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    now = datetime.now(UTC).isoformat()
    history = [
        {
            "task_id": "phase72-success",
            "goal": PHASE72_CONTROLLED_GOAL,
            "domain": "Generic",
            "status": "completed",
            "created_at": now,
            "updated_at": now,
            "hitl_response": "approve",
            "result": _phase72_result(),
            "evidence_bundle_ref": {"evidence_bundle_id": "evb_phase72"},
        },
        {
            "task_id": "phase72-expired",
            "goal": PHASE72_CONTROLLED_GOAL,
            "domain": "Generic",
            "status": "failed",
            "created_at": now,
            "updated_at": now,
            "error_code": "hitl_timeout",
        },
    ]

    async def _fake_safe_state_store():
        return object()

    async def _fake_store_cache_get(_store, _key: str):
        return None

    async def _fake_read_task_history_state(_store):
        return history

    monkeypatch.setattr(metrics_module, "_safe_state_store", _fake_safe_state_store)
    monkeypatch.setattr(metrics_module, "_store_cache_get", _fake_store_cache_get)
    monkeypatch.setattr(metrics_module, "read_task_history_state", _fake_read_task_history_state)
    monkeypatch.setattr(
        metrics_module,
        "get_settings",
        lambda: SimpleNamespace(job_apply=SimpleNamespace(jobs_dir=str(tmp_path / "jobs"))),
    )

    metrics = await metrics_module.get_metrics()
    assert metrics.tasks_today == 2
    assert metrics.success_rate == 50.0
    assert metrics.hitl_rate == 50.0
    assert metrics.jobs_applied == 0


def test_phase72_forbidden_signature_scan_is_action_specific() -> None:
    safe_text = (
        "Goal says: Do not click anything. Do not submit anything. "
        "Do not log in. Do not apply to jobs. Domain: Generic. "
        "recent_human_approval=True auto_approve=False automation_mode=False"
    )
    assert scan_forbidden_phase72_signatures(safe_text) == ()

    unsafe_text = (
        'capability=web.click {"capability":"web.submit"} '
        "automation_mode=True qlora enabled"
    )
    findings = scan_forbidden_phase72_signatures(unsafe_text)
    assert "capability=web.click" in findings
    assert '"capability":"web.submit"' in findings
    assert "automation_mode=True" in findings
    assert "qlora enabled" in findings
