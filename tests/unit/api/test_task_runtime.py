from __future__ import annotations

import pytest

from aria.api import task_runtime
from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult


def test_finalize_brain_run_outcome_forces_terminal_failure_for_non_terminal_status() -> None:
    outcome = task_runtime.finalize_brain_run_outcome({"task_status": "running"})
    assert outcome.status == "failed"
    assert outcome.error_code == "executor_no_terminal_state"
    assert outcome.error == "non_terminal_final_state"
    assert outcome.forced_terminal is True


def test_status_mapping_for_store_and_ws_are_consistent_with_contracts() -> None:
    assert task_runtime.map_status_for_task_store("cancelled") == "stopped"
    assert task_runtime.map_status_for_ws_ui("cancelled") == "cancelled"
    assert task_runtime.map_status_for_task_store("waiting_human") == "blocked"
    assert task_runtime.map_status_for_ws_ui("waiting_human") == "blocked"


def test_task_result_state_fields_are_bounded_and_include_evidence() -> None:
    fields = task_runtime.task_result_state_fields(
        {
            "last_response": "Title: Example Domain",
            "demo_result": {"title": "Example Domain", "status": "completed"},
            "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-demo"}},
            "unbounded_internal_state": {"ignored": True},
        },
    )

    assert fields == {
        "last_response": "Title: Example Domain",
        "result": {"title": "Example Domain", "status": "completed"},
        "evidence_bundle_ref": {"evidence_bundle_id": "evb-demo"},
    }


def test_task_result_state_fields_preserve_structured_controlled_result() -> None:
    structured = {
        "page_title": "Download Python | Python.org",
        "url": "https://www.python.org/downloads/",
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "status": "completed",
        "evidence": "data/artifacts/evidence/demo/manifest.json",
    }

    fields = task_runtime.task_result_state_fields(
        {
            "last_response": "Page title: Download Python | Python.org",
            "demo_result": structured,
            "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-downloads"}},
        },
    )

    assert fields["result"] == structured
    assert fields["evidence_bundle_ref"]["evidence_bundle_id"] == "evb-downloads"


def test_task_result_state_fields_preserve_richer_private_demo_result() -> None:
    richer = {
        "page_title": "Download Python | Python.org",
        "url": "https://www.python.org/downloads/",
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
        "alternate_os_links_text": (
            "Looking for Python with a different OS? Python for Windows, Linux/UNIX, "
            "macOS, Android, other"
        ),
        "testing_release_links_text": (
            "Want to help test development versions of Python 3.15? Pre-releases, Docker images"
        ),
        "release_notes_label": "Release notes",
        "status": "completed",
        "evidence": "data/artifacts/evidence/demo/manifest.json",
    }

    fields = task_runtime.task_result_state_fields(
        {
            "last_response": "Page title: Download Python | Python.org",
            "demo_result": richer,
            "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-richer"}},
        },
    )

    assert fields["result"] == richer
    assert fields["evidence_bundle_ref"]["evidence_bundle_id"] == "evb-richer"


@pytest.mark.asyncio
async def test_prepare_task_execution_skips_dependency_probe_when_prevalidated() -> None:
    calls = {"count": 0}

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202, ANN002, ANN003
        calls["count"] += 1
        return MCPTaskBootstrapResult(
            required=True,
            connected=False,
            selected_server=None,
            attempted_servers=("cursor",),
            diagnostics={"last_error_code": "MCP_PORT_CLOSED"},
        )

    async def _fake_get_brain() -> object:
        return object()

    preparation = await task_runtime.prepare_task_execution(
        domain="desktop",
        user_preferences=None,
        ensure_mcp_ready_for_task_fn=_fake_bootstrap,
        get_brain_fn=_fake_get_brain,
        dependencies_ready=True,
    )
    assert preparation.ready is True
    assert calls["count"] == 0


@pytest.mark.asyncio
async def test_run_task_execution_forces_failed_when_brain_returns_running() -> None:
    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202, ANN002, ANN003
        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            return {"task_status": "running"}

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    outcome = await task_runtime.run_task_execution(
        goal="test goal",
        domain="desktop",
        session_id="s1",
        user_id="u1",
        user_preferences=None,
        ensure_mcp_ready_for_task_fn=_fake_bootstrap,
        get_brain_fn=_fake_get_brain,
    )
    assert outcome.status == "failed"
    assert outcome.error_code == "executor_no_terminal_state"


@pytest.mark.asyncio
async def test_execute_prepared_task_honors_stop_before_brain_run() -> None:
    calls = {"brain": 0}

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            calls["brain"] += 1
            return {"task_status": "completed"}

    class _FakeStore:
        async def get_flag(self, _name: str) -> bool:
            return True

    async def _fake_get_store() -> _FakeStore:
        return _FakeStore()

    preparation = task_runtime.TaskRunPreparation(
        ready=True,
        brain=_FakeBrain(),
        runtime_user_preferences=None,
        error=None,
        error_code=None,
        dependency_result=None,
    )
    outcome = await task_runtime.execute_prepared_task(
        preparation=preparation,
        goal="goal",
        domain="generic",
        session_id="stopped-session",
        get_state_store_fn=_fake_get_store,
    )

    assert calls["brain"] == 0
    assert outcome.status == "cancelled"
    assert outcome.error_code == "stop_requested"


@pytest.mark.asyncio
async def test_resolve_task_domain_fallback_detects_web_goal_when_router_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingRouter:
        async def route_task(self, _goal: str):  # noqa: ANN001
            raise RuntimeError("router unavailable")

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FailingRouter(),
    )

    resolved = await task_runtime.resolve_task_domain(
        "go to digikala.com and extract offers",
        "auto",
    )
    assert resolved == "job_apply"
