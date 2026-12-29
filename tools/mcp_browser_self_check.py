"""Quick MCP browser tool self-check (no UI, no full E2E)."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.core.mcp.client import ARIAMCPClient, MCPToolError

_DEFAULT_DIAGNOSTICS_PATH = Path("outputs/mcp_self_check_diagnostics.json")
_NPX_WARNING_CODE = "NPM_NPX_NOT_FOUND"


def _find_tool(client: ARIAMCPClient, suffix: str) -> str | None:
    for tool in client.get_available_tools():
        if tool.endswith(f".{suffix}") or tool == suffix:
            return tool
    return None


def _probe_wrapper(node: str, wrapper: Path) -> dict[str, Any] | None:
    try:
        proc = subprocess.run(  # noqa: S603
            [node, str(wrapper), "--probe"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:  # noqa: BLE001
        return {"probe_error": str(exc)}

    stdout = (proc.stdout or "").strip()
    if not stdout:
        return {"probe_error": "empty_probe_output", "returncode": proc.returncode}
    try:
        payload = json.loads(stdout)
    except json.JSONDecodeError:
        return {
            "probe_error": "invalid_probe_json",
            "returncode": proc.returncode,
            "stdout": stdout[:240],
        }
    payload["returncode"] = proc.returncode
    return payload


def _load_runtime_diagnostics(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            records.append(payload)
    return records


async def _run_check(timeout_ms: int) -> dict[str, Any]:
    wrapper = Path("tools/cursor-mcp-server.js")
    node = shutil.which("node")
    if not node:
        return {"ok": False, "code": "NODE_NOT_FOUND", "message": "node executable not found in PATH"}
    if not wrapper.exists():
        return {"ok": False, "code": "MCP_WRAPPER_MISSING", "message": "tools/cursor-mcp-server.js not found"}

    warnings: list[dict[str, str]] = []
    wrapper_probe = await asyncio.to_thread(_probe_wrapper, node, wrapper)
    if isinstance(wrapper_probe, dict):
        npx_available = bool(wrapper_probe.get("npxAvailable", True))
        diagnostic_code = str(wrapper_probe.get("diagnostic_code") or "").strip()
        if not npx_available or diagnostic_code == _NPX_WARNING_CODE:
            warnings.append(
                {
                    "code": _NPX_WARNING_CODE,
                    "hint": "Ensure Node installation directory is on PATH; verify npx --version",
                },
            )

    runtime_diagnostics_file = Path("outputs/mcp_wrapper_runtime_diagnostics.jsonl")
    runtime_diagnostics_file.parent.mkdir(parents=True, exist_ok=True)
    if runtime_diagnostics_file.exists():
        runtime_diagnostics_file.unlink()

    previous_diag_file = os.environ.get("ARIA_MCP_DIAGNOSTICS_FILE")
    os.environ["ARIA_MCP_DIAGNOSTICS_FILE"] = str(runtime_diagnostics_file)

    client = ARIAMCPClient()
    client._tool_timeout_ms = timeout_ms
    client._nav_timeout_ms = timeout_ms
    client._screenshot_timeout_ms = timeout_ms

    context = {
        "run_id": "mcp-self-check",
        "step_id": "smoke-step",
        "trace_id": f"mcp-smoke-{uuid.uuid4().hex[:8]}",
    }

    result: dict[str, Any] | None = None
    try:
        connected = await client.connect(
            "cursor",
            [node, str(wrapper), "--diagnostics-file", str(runtime_diagnostics_file)],
        )
        if not connected:
            diagnostics = client.get_health_snapshot()
            result = {
                "ok": False,
                "code": diagnostics.get("last_error_code"),
                "message": diagnostics.get("last_error_message"),
                "diagnostics": diagnostics,
                "warnings": warnings,
                "wrapper_probe": wrapper_probe,
            }
        else:
            nav_tool = _find_tool(client, "playwright_navigate")
            screenshot_tool = _find_tool(client, "playwright_screenshot")
            if not nav_tool or not screenshot_tool:
                result = {
                    "ok": False,
                    "code": "MCP_TOOL_NOT_FOUND",
                    "message": "Required MCP browser tools are unavailable.",
                    "tools": client.get_available_tools(),
                    "warnings": warnings,
                    "wrapper_probe": wrapper_probe,
                }
            else:
                await client.call_tool(
                    nav_tool,
                    {"url": "about:blank", "headless": True},
                    **context,
                )
                await client.call_tool(
                    screenshot_tool,
                    {
                        "name": f"aria_mcp_self_check_{uuid.uuid4().hex[:8]}",
                        "storeBase64": False,
                        "savePng": False,
                    },
                    **context,
                )

                result = {
                    "ok": True,
                    "code": "OK",
                    "checked_at": datetime.now(UTC).isoformat(),
                    "tools_checked": [nav_tool, screenshot_tool],
                    "diagnostics": client.get_health_snapshot(),
                    "warnings": warnings,
                    "wrapper_probe": wrapper_probe,
                }
    except MCPToolError as exc:
        result = {
            "ok": False,
            "code": exc.code,
            "message": str(exc),
            "tool_name": exc.tool_name,
            "phase": exc.phase,
            "timeout_ms": exc.timeout_ms,
            "elapsed_ms": exc.elapsed_ms,
            "hint": exc.hint,
            "diagnostics": client.get_health_snapshot(),
            "warnings": warnings,
            "wrapper_probe": wrapper_probe,
        }
    finally:
        await client.disconnect_all()
        if previous_diag_file is None:
            os.environ.pop("ARIA_MCP_DIAGNOSTICS_FILE", None)
        else:
            os.environ["ARIA_MCP_DIAGNOSTICS_FILE"] = previous_diag_file
        await asyncio.sleep(0.2)

    runtime_records = _load_runtime_diagnostics(runtime_diagnostics_file)
    for record in runtime_records:
        code = str(record.get("code") or "").strip()
        hint = str(record.get("hint") or "").strip()
        if not code:
            continue
        if not any(item.get("code") == code for item in warnings):
            warnings.append({"code": code, "hint": hint})
    if result is None:
        result = {
            "ok": False,
            "code": "MCP_SELF_CHECK_FAILED",
            "message": "Self-check completed without a terminal result.",
            "warnings": warnings,
            "wrapper_probe": wrapper_probe,
        }
    result["warnings"] = warnings
    result["wrapper_runtime_diagnostics"] = runtime_records
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run quick MCP browser smoke checks.")
    parser.add_argument("--timeout-ms", type=int, default=12000, help="Per tool timeout budget in milliseconds.")
    parser.add_argument(
        "--diagnostics-path",
        default=str(_DEFAULT_DIAGNOSTICS_PATH),
        help="Path to write self-check diagnostics JSON.",
    )
    args = parser.parse_args()

    result = asyncio.run(_run_check(timeout_ms=max(args.timeout_ms, 1000)))
    diagnostics_path = Path(args.diagnostics_path)
    diagnostics_path.parent.mkdir(parents=True, exist_ok=True)
    diagnostics_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
