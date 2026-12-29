"""Regression coverage for fresh and repeat local vendor bootstrap runs.

The upstream repositories are disposable local Git fixtures; no third-party
source is fetched or included by these tests.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "vendor-clone.sh"
_VENDORS = (
    ("aihawk", "AIHAWK"),
    ("skyvern", "SKYVERN"),
    ("browser-use", "BROWSER_USE"),
    ("openadapt", "OPENADAPT"),
)


def _run(command: list[str], *, cwd: Path) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _fixture_environment(tmp_path: Path) -> dict[str, str]:
    env = os.environ.copy()
    sources = tmp_path / "sources"
    sources.mkdir()
    for name, prefix in _VENDORS:
        working = sources / f"{name}-working"
        remote = sources / f"{name}.git"
        _run(["git", "init", "-q", "-b", "main", str(working)], cwd=tmp_path)
        _run(["git", "config", "user.name", "ARIA vendor test"], cwd=working)
        _run(["git", "config", "user.email", "vendor-test@example.invalid"], cwd=working)
        (working / "LICENSE").write_text("fixture license\n", encoding="utf-8")
        (working / "upstream.txt").write_text(f"{name} fixture\n", encoding="utf-8")
        _run(["git", "add", "LICENSE", "upstream.txt"], cwd=working)
        _run(["git", "commit", "-q", "-m", "fixture"], cwd=working)
        revision = _run(["git", "rev-parse", "HEAD"], cwd=working)
        _run(["git", "clone", "-q", "--bare", str(working), str(remote)], cwd=tmp_path)
        env[f"ARIA_VENDOR_{prefix}_URL"] = str(remote)
        env[f"ARIA_VENDOR_{prefix}_REVISION"] = revision
    return env


def _workspace(tmp_path: Path) -> Path:
    root = tmp_path / "workspace"
    root.mkdir()
    for name, _ in _VENDORS:
        extensions = root / "vendor" / name / "aria_extensions"
        extensions.mkdir(parents=True)
        (extensions / "owner_marker.txt").write_text(name, encoding="utf-8")
    return root


def test_vendor_clone_preserves_extensions_and_is_idempotent(tmp_path: Path) -> None:
    """A second bootstrap should recognize pins and keep ARIA adapters intact."""
    env = _fixture_environment(tmp_path)
    root = _workspace(tmp_path)

    first = subprocess.run(
        ["bash", str(_SCRIPT)],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    second = subprocess.run(
        ["bash", str(_SCRIPT)],
        cwd=root,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )

    assert "fetched at" in first.stdout
    assert "already matches pinned commit" in second.stdout
    for name, prefix in _VENDORS:
        dest = root / "vendor" / name
        assert (dest / "upstream.txt").is_file()
        assert (dest / "aria_extensions" / "owner_marker.txt").read_text(encoding="utf-8") == name
        revision = env[f"ARIA_VENDOR_{prefix}_REVISION"]
        assert f"- Commit: {revision}" in (dest / "UPSTREAM_VERSION.md").read_text(encoding="utf-8")


def test_failed_archive_copy_keeps_destination_extension_only(tmp_path: Path) -> None:
    """A failed tar pipeline must not publish a partial upstream tree or marker."""
    env = _fixture_environment(tmp_path)
    root = _workspace(tmp_path)
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    fake_tar = fake_bin / "tar"
    fake_tar.write_text("#!/bin/sh\nexit 23\n", encoding="utf-8")
    fake_tar.chmod(0o755)
    env["PATH"] = f"{fake_bin}{os.pathsep}{env['PATH']}"

    failed = subprocess.run(
        ["bash", str(_SCRIPT)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert failed.returncode != 0
    for name, _ in _VENDORS:
        dest = root / "vendor" / name
        assert (dest / "aria_extensions" / "owner_marker.txt").is_file()
        assert not (dest / "upstream.txt").exists()
        assert not (dest / "UPSTREAM_VERSION.md").exists()
