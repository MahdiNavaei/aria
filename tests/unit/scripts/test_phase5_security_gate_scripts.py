from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run(repo_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    script = repo_root / "scripts" / "ci" / "check_phase5_tooling_gates.py"
    return subprocess.run(
        [sys.executable, str(script), "--repo-root", ".", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_phase5_gate_fails_without_signing_config() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = _run(repo_root)
    assert proc.returncode != 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is False
    assert "phase4_security_base" in payload["failed_checks"]


def test_phase5_gate_preserves_scorecard_with_signing_waiver() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = _run(repo_root, "--allow-missing-signing-config")
    payload = json.loads(proc.stdout)
    scorecard = next(c for c in payload["checks"] if c["name"] == "openssf_scorecard")
    # A test-only signing waiver must never waive scorecard evaluation.
    assert all(c["returncode"] == 0 for c in payload["checks"] if c["name"] != "openssf_scorecard")
    assert (proc.returncode == 0) is (scorecard["returncode"] == 0)
    assert payload["pass"] is scorecard["payload"]["pass"]
    assert payload["failed_checks"] == (
        [] if scorecard["returncode"] == 0 else ["openssf_scorecard"]
    )
