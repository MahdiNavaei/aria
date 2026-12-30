from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest


def test_mcp_wrapper_probe_reports_actionable_state() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available in this environment")

    script = Path("tools/cursor-mcp-server.js")
    assert script.exists(), "MCP wrapper script must exist"

    proc = subprocess.run(  # noqa: S603
        [node, str(script), "--probe"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert proc.returncode in {0, 2}
    payload = json.loads((proc.stdout or "{}").strip())
    assert payload["wrapper"] == "tools/cursor-mcp-server.js"
    assert "vendorEntry" in payload
    assert isinstance(payload["vendorExists"], bool)
    assert "configuredImpl" in payload
    assert "resolvedImpl" in payload
    assert "pathPatched" in payload
    assert "nodeDir" in payload
    assert "npxAvailable" in payload


def test_mcp_wrapper_probe_respects_impl_selection() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available in this environment")

    script = Path("tools/cursor-mcp-server.js")
    assert script.exists(), "MCP wrapper script must exist"

    env = dict(os.environ)
    env["ARIA_MCP_IMPL"] = "playwright-mcp"

    proc = subprocess.run(  # noqa: S603
        [node, str(script), "--probe"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )
    assert proc.returncode in {0, 2}
    payload = json.loads((proc.stdout or "{}").strip())
    assert payload["configuredImpl"] == "playwright-mcp"
    assert payload["resolvedImpl"] in {"playwright-mcp", "mcp-playwright", "custom"}


def test_mcp_wrapper_probe_reports_missing_npx_diagnostic() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available in this environment")

    script = Path("tools/cursor-mcp-server.js")
    assert script.exists(), "MCP wrapper script must exist"

    env = dict(os.environ)
    env["ARIA_MCP_TEST_FORCE_NPX_MISSING"] = "1"

    proc = subprocess.run(  # noqa: S603
        [node, str(script), "--probe"],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
        env=env,
    )
    assert proc.returncode in {0, 2}
    payload = json.loads((proc.stdout or "{}").strip())
    assert payload["npxForcedMissing"] is True
    assert payload["npxAvailable"] is False
    assert payload["diagnostic_code"] == "NPM_NPX_NOT_FOUND"
    assert "npx --version" in str(payload.get("diagnostic_hint", ""))


def test_mcp_wrapper_rejects_external_vendor_entry(tmp_path: Path) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not available")
    outside = tmp_path / "outside.js"
    outside.write_text("throw new Error('must never run');")
    env = dict(os.environ, ARIA_MCP_VENDOR_ENTRY=str(outside))
    result = subprocess.run(
        [node, "tools/cursor-mcp-server.js", "--probe"], capture_output=True,
        text=True, timeout=10, check=False, env=env,
    )
    assert result.returncode == 2
    assert "vendor directory" in result.stderr
    assert not result.stdout
