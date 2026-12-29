from __future__ import annotations

from pathlib import Path

from aria.core.policy_wall import rules


def test_phase03_safe_path_blocks_relative_traversal(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)

    unsafe, blocked = rules.has_unsafe_path(
        {"path": str(workspace / ".." / ".." / "outside.txt")},
        workspace_root=str(workspace),
    )
    assert unsafe is True
    assert isinstance(blocked, str) and blocked


def test_phase03_safe_path_blocks_symlink_escape(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir(parents=True, exist_ok=True)
    outside_file = tmp_path / "outside.txt"
    outside_file.write_text("x", encoding="utf-8")

    link_path = workspace / "escape-link"
    link_path.symlink_to(outside_file)

    unsafe, blocked = rules.has_unsafe_path(
        {"path": str(link_path)},
        workspace_root=str(workspace),
    )
    assert unsafe is True
    assert isinstance(blocked, str) and blocked
