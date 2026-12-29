from __future__ import annotations

from pathlib import Path

import yaml


_REQUIRED_TOOL_ALLOWLIST = {
    "web.navigate",
    "web.agent",
    "web.click",
    "web.fill",
    "web.select",
    "web.extract",
    "web.screenshot",
    "web.scroll",
    "web.wait",
    "web.upload",
    "desktop.click",
    "desktop.type",
    "desktop.window.maximize",
    "cursor.run_command",
    "fs.write",
    "ml.extract_job_info",
}

_REQUIRED_MCP_ALLOWLIST = {
    "cursor",
    "playwright",
    "mcp-playwright",
    "filesystem",
    "git",
    "fetch",
    "time",
    "memory",
    "sequentialthinking",
}

_REQUIRED_SAFE_DEMO_DOMAINS = {
    "example.com",
    "www.example.com",
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _allowlist_tools(config_name: str) -> set[str]:
    config_path = _repo_root() / "config" / config_name
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    tools = payload.get("policy_wall", {}).get("allowlist", {}).get("tools", [])
    return {str(item).strip() for item in tools if str(item).strip()}


def _allowlist_mcp(config_name: str) -> set[str]:
    config_path = _repo_root() / "config" / config_name
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    servers = payload.get("policy_wall", {}).get("allowlist", {}).get("mcp_servers", [])
    return {str(item).strip() for item in servers if str(item).strip()}


def _allowlist_domains(config_name: str) -> set[str]:
    config_path = _repo_root() / "config" / config_name
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    domains = payload.get("policy_wall", {}).get("allowlist", {}).get("domains", [])
    return {str(item).strip() for item in domains if str(item).strip()}


def test_policy_wall_yaml_allowlist_contains_required_runtime_tools() -> None:
    tools = _allowlist_tools("policy_wall.yaml")
    missing = sorted(_REQUIRED_TOOL_ALLOWLIST - tools)
    assert not missing, f"Missing required tools in config/policy_wall.yaml allowlist: {missing}"


def test_safety_yaml_policy_wall_allowlist_contains_required_runtime_tools() -> None:
    tools = _allowlist_tools("safety.yaml")
    missing = sorted(_REQUIRED_TOOL_ALLOWLIST - tools)
    assert not missing, f"Missing required tools in config/safety.yaml allowlist: {missing}"


def test_policy_wall_yaml_allowlist_contains_web_agent() -> None:
    config_path = _repo_root() / "config" / "policy_wall.yaml"
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    tools = payload.get("policy_wall", {}).get("allowlist", {}).get("tools", [])
    assert "web.agent" in tools


def test_safety_yaml_policy_wall_allowlist_contains_web_agent() -> None:
    config_path = _repo_root() / "config" / "safety.yaml"
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    tools = payload.get("policy_wall", {}).get("allowlist", {}).get("tools", [])
    assert "web.agent" in tools


def test_policy_wall_yaml_allowlist_contains_required_mcp_servers() -> None:
    servers = _allowlist_mcp("policy_wall.yaml")
    missing = sorted(_REQUIRED_MCP_ALLOWLIST - servers)
    assert not missing, f"Missing required MCP servers in config/policy_wall.yaml allowlist: {missing}"


def test_policy_wall_yaml_allowlist_contains_safe_demo_domains() -> None:
    domains = _allowlist_domains("policy_wall.yaml")
    missing = sorted(_REQUIRED_SAFE_DEMO_DOMAINS - domains)
    assert not missing, f"Missing safe demo domains in config/policy_wall.yaml allowlist: {missing}"


def test_safety_yaml_policy_wall_allowlist_contains_required_mcp_servers() -> None:
    servers = _allowlist_mcp("safety.yaml")
    missing = sorted(_REQUIRED_MCP_ALLOWLIST - servers)
    assert not missing, f"Missing required MCP servers in config/safety.yaml allowlist: {missing}"


def test_tooling_execution_authorized_endpoints_contains_required_mcp_servers() -> None:
    config_path = _repo_root() / "config" / "tooling_execution.yaml"
    payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    endpoints = payload.get("tooling_execution", {}).get("sandbox", {}).get("mcp_authorized_endpoints", [])
    normalized = {str(item).strip() for item in endpoints if str(item).strip()}
    missing = sorted(_REQUIRED_MCP_ALLOWLIST - normalized)
    assert not missing, f"Missing required MCP endpoints in config/tooling_execution.yaml: {missing}"
