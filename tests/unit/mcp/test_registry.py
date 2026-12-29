from __future__ import annotations

from pathlib import Path

from aria.core.mcp.registry import (
    build_mcp_catalog_entries,
    check_server_availability,
    clear_mcp_registry_cache,
    get_mcp_server_metadata,
    load_mcp_registry,
    resolve_default_connect_target,
)


def test_registry_loads_curated_servers() -> None:
    clear_mcp_registry_cache()
    registry = load_mcp_registry(force_reload=True)
    for required in ("cursor", "playwright", "filesystem", "git", "fetch", "time", "memory", "sequentialthinking"):
        assert required in registry


def test_registry_resolves_default_connect_target_for_fetch_managed_launcher() -> None:
    command, endpoint = resolve_default_connect_target("fetch")
    assert command is not None
    assert Path(command[0]).name.lower() in {"python", "python.exe"}
    assert command[1] == "tools/mcp/managed/launch_python_mcp.py"
    assert endpoint is not None
    assert "launch_python_mcp.py fetch" in endpoint


def test_registry_catalog_contains_scoring_metadata_fields() -> None:
    entries = build_mcp_catalog_entries(
        allowlisted_servers={"cursor", "playwright"},
        authorized_servers={"cursor", "playwright", "memory"},
        connected_servers={"cursor"},
    )
    by_name = {item["server_name"]: item for item in entries}
    assert "cursor" in by_name
    assert "filesystem" in by_name
    assert "reliability" in by_name["filesystem"]
    assert "latency_ms" in by_name["filesystem"]
    assert "risk" in by_name["filesystem"]
    assert "cost" in by_name["filesystem"]


def test_registry_availability_check_reports_missing_required_path() -> None:
    meta = get_mcp_server_metadata("cursor")
    assert meta is not None
    available, reason = check_server_availability(meta)
    # Cursor wrapper exists in this repository; if it disappears the reason is explicit.
    if not available:
        assert reason is not None and "Missing" in reason
