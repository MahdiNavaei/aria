from __future__ import annotations

import importlib

import pytest

from aria.api.routes import tasks as tasks_routes


@pytest.mark.asyncio
async def test_rest_and_ws_domain_resolution_are_identical_for_auto_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from aria.api.websocket import server as websocket_server

    websocket_server = importlib.reload(websocket_server)

    class _FailingRouter:
        async def route_task(self, _goal: str):  # noqa: ANN001
            raise RuntimeError("router unavailable")

    monkeypatch.setattr(
        "aria.core.router.task_router.get_task_router",
        lambda: _FailingRouter(),
    )

    goals = [
        "go to digikala.com and extract offers",
        "apply to backend jobs quickly",
        "open excel and fill a table",
        "refactor this repository in cursor",
    ]

    for goal in goals:
        rest_domain = await tasks_routes._resolve_domain(goal, "auto")
        ws_domain = await websocket_server._resolve_domain(goal, "auto")
        assert rest_domain == ws_domain


@pytest.mark.asyncio
async def test_rest_and_ws_preserve_generic_domain() -> None:
    from aria.api.websocket import server as websocket_server

    rest_domain = await tasks_routes._resolve_domain("سلام", "generic")
    ws_domain = await websocket_server._resolve_domain("سلام", "generic")
    assert rest_domain == ws_domain == "generic"

