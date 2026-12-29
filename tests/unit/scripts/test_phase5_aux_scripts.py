from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run(repo_root: Path, rel_script: str, *args: str) -> subprocess.CompletedProcess[str]:
    script = repo_root / rel_script
    return subprocess.run(
        [sys.executable, str(script), "--repo-root", ".", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )


def test_phase5_adapter_contract_script_passes() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = _run(repo_root, "scripts/ci/check_adapter_evidence_contract.py")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True


def test_phase5_dependency_review_script_passes() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = _run(repo_root, "scripts/ci/check_dependency_review_gate.py")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True


def test_phase5_scorecard_script_passes() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = _run(repo_root, "scripts/ci/check_openssf_scorecard.py")
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
