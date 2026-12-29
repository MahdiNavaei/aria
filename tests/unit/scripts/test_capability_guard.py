from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_capability_presence_fails_on_missing_path(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/capability_guard/baseline.yml",
        """
required_paths:
  - src/aria/core/brain/graph.py
required_entrypoints:
  - aria.cli.main:cli
""".strip(),
    )
    _write(repo / "contracts/capability_guard/exceptions.yml", "exceptions: []\n")
    _write(
        repo / "pyproject.toml",
        """
[project]
name = "x"
version = "0.0.1"
[project.scripts]
aria = "aria.cli.main:cli"
""".strip(),
    )
    script = Path(__file__).resolve().parents[3] / "scripts/ci/check_capability_presence.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert "src/aria/core/brain/graph.py" in payload["missing_paths"]


def test_capability_presence_passes_with_exception(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/capability_guard/baseline.yml",
        """
required_paths:
  - src/aria/core/brain/graph.py
required_entrypoints:
  - aria.cli.main:cli
""".strip(),
    )
    _write(
        repo / "contracts/capability_guard/exceptions.yml",
        """
exceptions:
  - src/aria/core/brain/graph.py
""".strip(),
    )
    _write(
        repo / "pyproject.toml",
        """
[project]
name = "x"
version = "0.0.1"
[project.scripts]
aria = "aria.cli.main:cli"
""".strip(),
    )
    script = Path(__file__).resolve().parents[3] / "scripts/ci/check_capability_presence.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
