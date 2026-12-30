from pathlib import Path

import pytest

from tools.mcp.managed import launch_python_mcp


def test_unknown_server_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(launch_python_mcp, "_REPO_ROOT", tmp_path)
    with pytest.raises(SystemExit, match="Unknown"):
        launch_python_mcp._resolve_server("os")


def test_symlinked_vendor_escape_rejected(monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    outside = tmp_path / "outside"
    repo.mkdir()
    outside.mkdir()
    (repo / "vendor").symlink_to(outside, target_is_directory=True)
    (outside / "servers/src/fetch/src").mkdir(parents=True)
    monkeypatch.setattr(launch_python_mcp, "_REPO_ROOT", repo)
    with pytest.raises(SystemExit, match="escapes"):
        launch_python_mcp._resolve_server("fetch")
