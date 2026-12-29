from __future__ import annotations

from types import SimpleNamespace

from concurrent.futures import ThreadPoolExecutor

import pytest

from aria.core.mcp import selector as selector_module


class _FakeMcpClient:
    def __init__(self, sessions: dict[str, object]) -> None:
        self.sessions = sessions


def _fake_settings(*, allowlisted: list[str], authorized: list[str], trust_enabled: bool = False) -> SimpleNamespace:
    return SimpleNamespace(
        policy_wall=SimpleNamespace(
            allowlist=SimpleNamespace(
                mcp_servers=list(allowlisted),
            ),
        ),
        tooling_execution=SimpleNamespace(
            sandbox=SimpleNamespace(
                enabled=True,
                require_for_capabilities=["cursor.run_command"],
                mcp_authorized_endpoints=list(authorized),
            ),
            trust=SimpleNamespace(enabled=trust_enabled),
        ),
    )


def _install_temp_stores(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # noqa: ANN001
    learning = selector_module._MCPSelectionLearningStore(tmp_path / "learning.sqlite3")
    pins = selector_module._MCPSessionPinStore(tmp_path / "pins.sqlite3")
    monkeypatch.setattr(selector_module, "_LEARNING_STORE", learning)
    monkeypatch.setattr(selector_module, "_PIN_STORE", pins)


def test_selector_prefers_connected_cursor_for_cursor_edit(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    _install_temp_stores(monkeypatch, tmp_path)
    monkeypatch.setattr(
        selector_module,
        "get_settings",
        lambda: _fake_settings(
            allowlisted=["cursor", "filesystem", "git", "fetch", "time", "memory", "playwright", "mcp-playwright", "sequentialthinking"],
            authorized=["cursor", "filesystem", "git"],
        ),
    )

    result = selector_module.select_mcp_for_step(
        capability="cursor.edit",
        domain="cursor",
        session_id="sess-1",
        user_preferences=None,
        mcp_client=_FakeMcpClient({"cursor": object()}),
    )

    assert result.required is True
    assert result.selected_server == "cursor"
    assert "filesystem" in result.fallback_servers


def test_selector_enforces_sandbox_authorization_for_required_capability(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    _install_temp_stores(monkeypatch, tmp_path)
    monkeypatch.setattr(
        selector_module,
        "get_settings",
        lambda: _fake_settings(
            allowlisted=["cursor", "filesystem", "git", "playwright", "mcp-playwright", "fetch", "time", "memory", "sequentialthinking"],
            authorized=["cursor"],  # filesystem/git intentionally unauthorized
        ),
    )

    result = selector_module.select_mcp_for_step(
        capability="cursor.run_command",
        domain="cursor",
        session_id="sess-2",
        user_preferences={"mcp": {"preferred_server": "filesystem"}},
        mcp_client=_FakeMcpClient({"filesystem": object(), "cursor": object()}),
    )

    assert result.selected_server == "cursor"
    blocked = {item.server_name: item for item in result.candidates if not item.allowed}
    assert "filesystem" in blocked
    assert blocked["filesystem"].blocked_reason == "blocked_by_sandbox_authorization"


def test_selector_learning_loop_updates_pinning(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    _install_temp_stores(monkeypatch, tmp_path)
    monkeypatch.setattr(
        selector_module,
        "get_settings",
        lambda: _fake_settings(
            allowlisted=["cursor", "filesystem", "git", "playwright", "mcp-playwright", "fetch", "time", "memory", "sequentialthinking"],
            authorized=["cursor", "filesystem", "git"],
        ),
    )

    selector_module.record_mcp_selection_outcome(
        capability="cursor.edit",
        session_id="sess-3",
        server_name="filesystem",
        success=True,
        latency_ms=120,
        error_code=None,
    )
    pinned = selector_module._PIN_STORE.get_pinned_server(session_id="sess-3", capability="cursor.edit")
    assert pinned == "filesystem"

    selector_module.record_mcp_selection_outcome(
        capability="cursor.edit",
        session_id="sess-3",
        server_name="filesystem",
        success=False,
        latency_ms=200,
        error_code="MCP_TOOL_PROTOCOL_ERROR",
    )
    cleared = selector_module._PIN_STORE.get_pinned_server(session_id="sess-3", capability="cursor.edit")
    assert cleared is None

def test_default_mcp_state_uses_local_data_not_tracked_reports():
    assert selector_module._LEARNING_STORE_PATH.parts[:2] == ("data", "mcp")
    assert selector_module._PIN_STORE_PATH.parts[:2] == ("data", "mcp")
    assert selector_module._LEARNING_STORE_PATH.suffix == ".sqlite3"


def test_concurrent_mcp_outcomes_across_independent_store_instances(tmp_path):
    learning_path = tmp_path / "selection.sqlite3"
    pin_path = tmp_path / "pins.sqlite3"
    def record(i):
        learning = selector_module._MCPSelectionLearningStore(learning_path)
        pins = selector_module._MCPSessionPinStore(pin_path)
        learning.record(capability="web.extract", server_name="playwright",
                        success=i % 2 == 0, latency_ms=50, error_code=None)
        pins.pin_server(session_id=f"session-{i}", capability="web.extract",
                        server_name=f"browser-{i}")
    with ThreadPoolExecutor(max_workers=12) as pool:
        list(pool.map(record, range(60)))
    learning = selector_module._MCPSelectionLearningStore(learning_path)
    stats = learning.get_stats(capability="web.extract", server_name="playwright")
    assert stats["success_count"] == 30
    assert stats["failure_count"] == 30
    assert stats["total_calls"] == 60
    pins = selector_module._MCPSessionPinStore(pin_path)
    for i in range(60):
        assert pins.get_pinned_server(session_id=f"session-{i}", capability="web.navigate") == f"browser-{i}"
    assert pins.get_pinned_server(session_id="unrelated", capability="web.navigate") is None
    pins.clear_pin(session_id="session-1", capability="web.navigate", server_name="wrong")
    assert pins.get_pinned_server(session_id="session-1", capability="web.navigate") == "browser-1"
    pins.clear_pin(session_id="session-1", capability="web.navigate", server_name="browser-1")
    assert pins.get_pinned_server(session_id="session-1", capability="web.navigate") is None
    assert pins.get_pinned_server(session_id="session-2", capability="web.navigate") == "browser-2"


def _record_in_worker(learning_path, pin_path, start, count):
    learning = selector_module._MCPSelectionLearningStore(learning_path)
    pins = selector_module._MCPSessionPinStore(pin_path)
    for i in range(start, start + count):
        learning.record(capability="web.extract", server_name="playwright",
                        success=i % 2 == 0, latency_ms=50, error_code=None)
        pins.pin_server(session_id=f"worker-{i}", capability="web.extract", server_name=f"browser-{i}")


def test_mcp_selection_transactions_survive_independent_worker_processes(tmp_path):
    from concurrent.futures import ProcessPoolExecutor
    from multiprocessing import get_context

    learning_path = tmp_path / "process-selection.sqlite3"
    pin_path = tmp_path / "process-pins.sqlite3"
    with ProcessPoolExecutor(max_workers=4, mp_context=get_context("spawn")) as workers:
        futures = [
            workers.submit(_record_in_worker, learning_path, pin_path, start, 20)
            for start in range(0, 80, 20)
        ]
        for job in futures:
            job.result(timeout=30)
    learning = selector_module._MCPSelectionLearningStore(learning_path)
    stats = learning.get_stats(capability="web.extract", server_name="playwright")
    assert (stats["total_calls"], stats["success_count"], stats["failure_count"]) == (80, 40, 40)
    pins = selector_module._MCPSessionPinStore(pin_path)
    for i in range(80):
        assert pins.get_pinned_server(session_id=f"worker-{i}", capability="web.navigate") == f"browser-{i}"
