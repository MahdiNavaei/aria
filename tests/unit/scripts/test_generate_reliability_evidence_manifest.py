from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_generate_reliability_evidence_manifest(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "generate_reliability_evidence_manifest.py"
    out = tmp_path / "manifest.json"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", ".", "--out", str(out)],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["pass"] is True
    assert isinstance(payload["required_tests"], list)
