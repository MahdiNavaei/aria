from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_replay_cli_requires_confirmation() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "replay_cli.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--trace-id", "trace-1"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 2
    payload = json.loads(proc.stdout)
    assert payload["error"] == "confirmation_required"

