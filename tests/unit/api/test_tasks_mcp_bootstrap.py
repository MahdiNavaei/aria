from __future__ import annotations

import json

import pytest

from aria.api.routes import tasks as tasks_routes
from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult


@pytest.mark.asyncio
async def test_run_brain_task_fails_fast_when_required_mcp_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_states: list[tuple[str, dict]] = []

    async def _fake_store_task_state(session_id: str, state: dict) -> None:
        captured_states.append((session_id, dict(state)))

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202
        return MCPTaskBootstrapResult(
            required=True,
            connected=False,
            selected_server=None,
            attempted_servers=("cursor",),
            diagnostics={
                "status": "disconnected",
                "last_error_code": "MCP_PORT_CLOSED",
                "retry_hint": "Start MCP server and retry.",
            },
        )

    async def _unexpected_get_brain():  # noqa: ANN202
        raise AssertionError("get_brain should not be called when required MCP bootstrap fails")

    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "ensure_mcp_ready_for_task", _fake_bootstrap)
    monkeypatch.setattr(tasks_routes, "get_brain", _unexpected_get_brain)

    await tasks_routes._run_brain_task(
        goal="open cursor and run command",
        domain="cursor",
        session_id="task-mcp-bootstrap",
        user_id="u1",
        user_preferences={"mcp": {"auto_connect": True}},
    )

    assert len(captured_states) >= 2
    _, final_state = captured_states[-1]
    assert final_state["status"] == "failed"
    assert final_state["error_code"] == "MCP_PORT_CLOSED"
    assert "MCP unavailable" in str(final_state["error"])


@pytest.mark.asyncio
async def test_resume_brain_task_persists_checkpoint_result(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_states: list[tuple[str, dict]] = []

    async def _fake_store_task_state(session_id: str, state: dict) -> None:
        captured_states.append((session_id, dict(state)))

    class _FakeBrain:
        async def resume(self, session_id: str) -> dict:
            assert session_id == "restart-session"
            return {
                "task_status": "completed",
                "last_response": "Page title: Download Python | Python.org",
                "demo_result": {
                    "page_title": "Download Python | Python.org",
                    "url": "https://www.python.org/downloads/",
                    "status": "completed",
                },
                "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-restart"}},
            }

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "get_brain", _fake_get_brain)

    await tasks_routes._resume_brain_task(
        session_id="restart-session",
        existing_state={
            "goal": "Read Python downloads",
            "domain": "generic",
            "user_id": "default",
        },
    )

    _, final_state = captured_states[-1]
    assert final_state["status"] == "completed"
    assert final_state["restart_resume_in_progress"] is False
    assert final_state["result"]["page_title"] == "Download Python | Python.org"
    assert final_state["evidence_bundle_ref"]["evidence_bundle_id"] == "evb-restart"


@pytest.mark.asyncio
async def test_resume_task_starts_restart_recovery_for_running_task(monkeypatch: pytest.MonkeyPatch) -> None:
    captured_states: list[tuple[str, dict]] = []
    spawned: list[str] = []

    async def _fake_set_flag(session_id: str, flag: str, *, value: bool) -> None:
        assert session_id == "restart-route-session"
        assert flag == "pause"
        assert value is False

    async def _fake_read_task_state(session_id: str) -> dict:
        assert session_id == "restart-route-session"
        return {
            "status": "running",
            "goal": "Read Python downloads",
            "domain": "generic",
            "user_id": "default",
        }

    async def _fake_store_task_state(session_id: str, state: dict) -> None:
        captured_states.append((session_id, dict(state)))

    def _fake_spawn(_coro, *, name: str):  # noqa: ANN001
        spawned.append(name)
        _coro.close()
        return None

    monkeypatch.setattr(tasks_routes, "_set_flag", _fake_set_flag)
    monkeypatch.setattr(tasks_routes, "_read_task_state", _fake_read_task_state)
    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "_spawn_background_task", _fake_spawn)

    response = await tasks_routes.resume_task("restart-route-session")

    assert response == {"status": "resume_started"}
    assert captured_states[-1][1]["restart_resume_in_progress"] is True
    assert spawned == ["brain_resume:restart-route-session"]


def test_task_result_fields_recover_compact_evidence_payload(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    monkeypatch.chdir(tmp_path)
    payload_dir = (
        tmp_path
        / "data"
        / "artifacts"
        / "evidence"
        / "2026-06-05"
        / "resume-result"
        / "step_2"
        / "evb-result"
    )
    payload_dir.mkdir(parents=True)
    (payload_dir / "result_payload_compact.json").write_text(
        json.dumps(
            {
                "page_title": "Download Python | Python.org",
                "current_url": "https://www.python.org/downloads/",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
                "status": "ok",
            },
        ),
        encoding="utf-8",
    )

    fields = tasks_routes._task_result_state_fields_with_evidence_payload(
        {
            "last_result": {
                "evidence_bundle_ref": {
                    "artifact_paths": ["result_payload_compact.json"],
                    "created_at": "2026-06-05T05:30:06Z",
                    "run_id": "resume-result",
                    "step_id": "step_2",
                    "evidence_bundle_id": "evb-result",
                },
            },
        },
    )

    assert fields["result"]["page_title"] == "Download Python | Python.org"
    assert fields["result"]["url"] == "https://www.python.org/downloads/"
    assert fields["result"]["status"] == "completed"
    assert fields["result"]["evidence"].endswith("/resume-result/step_2/evb-result/manifest.json")
    assert "Page title: Download Python | Python.org" in fields["last_response"]
