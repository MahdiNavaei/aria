from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from aria.core.mcp.endpoint import MCPResolveError, resolve_mcp_endpoint


def _settings() -> SimpleNamespace:
    return SimpleNamespace(
        mcp=SimpleNamespace(
            endpoint="stdio://cursor-mcp-server",
            transport=None,
            port=8931,
            cmd=None,
            args=[],
        ),
    )


def test_default_endpoint_prefers_tools_wrapper(tmp_path: Path) -> None:
    wrapper = tmp_path / "tools" / "cursor-mcp-server.js"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text("// wrapper", encoding="utf-8")

    resolved = resolve_mcp_endpoint(
        env={},
        project_root=tmp_path,
        settings=_settings(),
    )

    assert resolved.transport == "stdio"
    assert resolved.configured_endpoint == "stdio://cursor-mcp-server"
    assert resolved.command is not None
    assert Path(resolved.command[1]).resolve() == wrapper.resolve()
    assert "cursor-mcp-server.js" in resolved.start_command_hint


def test_default_endpoint_falls_back_to_vendor_when_wrapper_missing(tmp_path: Path) -> None:
    vendor = tmp_path / "vendor" / "mcp-playwright" / "dist" / "index.js"
    vendor.parent.mkdir(parents=True, exist_ok=True)
    vendor.write_text("// vendor", encoding="utf-8")

    resolved = resolve_mcp_endpoint(
        env={},
        project_root=tmp_path,
        settings=_settings(),
    )

    assert resolved.transport == "stdio"
    assert resolved.configured_endpoint == "stdio://cursor-mcp-server"
    assert resolved.command is not None
    assert Path(resolved.command[1]).resolve() == vendor.resolve()
    assert "mcp-playwright" in resolved.start_command_hint


def test_endpoint_resolution_raises_script_missing_when_no_candidates(tmp_path: Path) -> None:
    with pytest.raises(MCPResolveError) as exc_info:
        resolve_mcp_endpoint(
            env={},
            project_root=tmp_path,
            settings=_settings(),
        )

    assert exc_info.value.code == "MCP_SCRIPT_MISSING"
    assert "tools/cursor-mcp-server.js" in str(exc_info.value)


def test_explicit_legacy_command_falls_back_to_real_script(tmp_path: Path) -> None:
    wrapper = tmp_path / "tools" / "cursor-mcp-server.js"
    wrapper.parent.mkdir(parents=True, exist_ok=True)
    wrapper.write_text("// wrapper", encoding="utf-8")

    resolved = resolve_mcp_endpoint(
        command=["node", "cursor-mcp-server.js"],
        env={},
        project_root=tmp_path,
        settings=_settings(),
    )

    assert resolved.command is not None
    assert resolved.configured_endpoint == "stdio://node cursor-mcp-server.js"
    assert Path(resolved.command[1]).resolve() == wrapper.resolve()
    assert resolved.fallback_used is True


def test_http_endpoint_from_env_is_supported(tmp_path: Path) -> None:
    resolved = resolve_mcp_endpoint(
        env={"ARIA_MCP_ENDPOINT": "http://127.0.0.1:8931"},
        project_root=tmp_path,
        settings=_settings(),
    )
    assert resolved.transport == "http"
    assert resolved.configured_endpoint == "http://127.0.0.1:8931"
    assert resolved.url == "http://127.0.0.1:8931"
