from __future__ import annotations

from types import SimpleNamespace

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
    learning = selector_module._MCPSelectionLearningStore(tmp_path / "learning.json")
    pins = selector_module._MCPSessionPinStore(tmp_path / "pins.json")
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
