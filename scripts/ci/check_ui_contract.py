#!/usr/bin/env python3
"""Run UI contract checks (imports + execution boundaries)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _run(script: str, args: list[str]) -> int:
    cmd = [sys.executable, script, *args]
    completed = subprocess.run(cmd, cwd=_project_root(), check=False)  # noqa: S603
    return completed.returncode


def main() -> int:
    """Run both UI contract checks and propagate failure code."""
    args = sys.argv[1:]
    rc1 = _run("scripts/ci/check-ui-imports.py", args)
    rc2 = _run("scripts/ci/check-ui-execution.py", args)
    return 0 if rc1 == 0 and rc2 == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
