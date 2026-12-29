from __future__ import annotations

from aria.core.policy_wall import rules


def test_safe_path_rule_detects_outside_workspace(tmp_path) -> None:  # type: ignore[no-untyped-def]
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / ".." / "outside.txt"
    unsafe, blocked = rules.has_unsafe_path(
        {"path": str(outside)},
        workspace_root=str(workspace),
    )
    assert unsafe is True
    assert blocked is not None


def test_dangerous_command_rule_detects_token_match() -> None:
    assert rules.is_dangerous_command("powershell -enc abc", ["powershell -enc"]) is True
    assert rules.is_dangerous_command("echo hello", ["powershell -enc"]) is False

