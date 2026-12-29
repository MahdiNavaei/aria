from __future__ import annotations

import asyncio

import pytest

from aria.api.routes import tasks as tasks_routes


@pytest.mark.asyncio
async def test_tasks_resolve_domain_keeps_generic() -> None:
    """Generic domain stays generic (respond-only flow), not mapped to desktop."""
    resolved = await tasks_routes._resolve_domain("سلام", "generic")
    assert resolved == "generic"


@pytest.mark.asyncio
async def test_tasks_resolve_domain_auto_uses_router(monkeypatch: pytest.MonkeyPatch) -> None:
    class _FakeRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            return "cursor"

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FakeRouter(),
    )

    resolved = await tasks_routes._resolve_domain("refactor this file", "auto")
    assert resolved == "cursor"


@pytest.mark.asyncio
async def test_tasks_resolve_domain_auto_falls_back_on_router_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            raise RuntimeError("router unavailable")

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FailingRouter(),
    )

    resolved = await tasks_routes._resolve_domain("do something", "auto")
    assert resolved == "desktop"


@pytest.mark.asyncio
async def test_tasks_resolve_domain_auto_fallback_detects_job_keywords(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            raise RuntimeError("router unavailable")

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FailingRouter(),
    )

    resolved = await tasks_routes._resolve_domain("apply to 5 backend jobs", "auto")
    assert resolved == "job_apply"


@pytest.mark.asyncio
async def test_tasks_resolve_domain_auto_fallback_detects_web_domains(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FailingRouter:
        async def route_task(self, goal: str):  # noqa: ANN001
            _ = goal
            raise RuntimeError("router unavailable")

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FailingRouter(),
    )

    resolved = await tasks_routes._resolve_domain(
        "go to digikala.com and collect offers",
        "auto",
    )
    assert resolved == "job_apply"


@pytest.mark.asyncio
async def test_run_brain_task_marks_failed_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    writes: list[dict[str, str]] = []

    async def _fake_store_task_state(_session_id: str, state: dict) -> None:  # noqa: ANN001
        writes.append(state)

    async def _fake_get_brain():  # noqa: ANN202
        raise RuntimeError("boom")

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202, ANN002, ANN003
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "get_brain", _fake_get_brain)
    monkeypatch.setattr(tasks_routes, "ensure_mcp_ready_for_task", _fake_bootstrap)

    await tasks_routes._run_brain_task(
        goal="test goal",
        domain="desktop",
        session_id="s1",
        user_id="u1",
    )

    assert writes[-1]["status"] == "failed"
    assert "boom" in str(writes[-1].get("error", ""))


@pytest.mark.asyncio
async def test_run_brain_task_marks_completed_when_brain_finishes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    writes: list[dict[str, str]] = []

    async def _fake_store_task_state(_session_id: str, state: dict) -> None:  # noqa: ANN001
        writes.append(state)

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            return {
                "task_status": "completed",
                "last_response": "Title: Example Domain",
                "demo_result": {"title": "Example Domain", "status": "completed"},
                "last_result": {"evidence_bundle_ref": {"evidence_bundle_id": "evb-demo"}},
            }

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202, ANN002, ANN003
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "get_brain", _fake_get_brain)
    monkeypatch.setattr(tasks_routes, "ensure_mcp_ready_for_task", _fake_bootstrap)

    await tasks_routes._run_brain_task(
        goal="test goal",
        domain="desktop",
        session_id="s2",
        user_id="u2",
    )

    assert writes[-1]["status"] == "completed"
    assert writes[-1]["last_response"] == "Title: Example Domain"
    assert writes[-1]["result"]["title"] == "Example Domain"
    assert writes[-1]["evidence_bundle_ref"]["evidence_bundle_id"] == "evb-demo"


@pytest.mark.asyncio
async def test_run_brain_task_forces_failed_on_non_terminal_brain_state(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    writes: list[dict[str, str]] = []

    async def _fake_store_task_state(_session_id: str, state: dict) -> None:  # noqa: ANN001
        writes.append(state)

    class _FakeBrain:
        async def run(self, **_kwargs):  # noqa: ANN003
            return {"task_status": "running"}

    async def _fake_get_brain() -> _FakeBrain:
        return _FakeBrain()

    async def _fake_bootstrap(*_args, **_kwargs):  # noqa: ANN202, ANN002, ANN003
        from aria.core.mcp.task_bootstrap import MCPTaskBootstrapResult

        return MCPTaskBootstrapResult(
            required=False,
            connected=False,
            selected_server=None,
            attempted_servers=(),
            diagnostics={},
        )

    monkeypatch.setattr(tasks_routes, "_store_task_state", _fake_store_task_state)
    monkeypatch.setattr(tasks_routes, "get_brain", _fake_get_brain)
    monkeypatch.setattr(tasks_routes, "ensure_mcp_ready_for_task", _fake_bootstrap)

    await tasks_routes._run_brain_task(
        goal="test goal",
        domain="desktop",
        session_id="s3",
        user_id="u3",
    )

    assert writes[-1]["status"] == "failed"
    assert writes[-1]["error_code"] == "executor_no_terminal_state"
