from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import subprocess
import sys


def test_phase10_gate_script_smoke_passes() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase10_load_soak_canary_gates.py",
            "--repo-root",
            ".",
            "--run-smoke",
            "--run-drills",
            "--run-internal-tools",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
    names = {item.get("name") for item in payload.get("checks", [])}
    assert "required_files" in names
    assert "required_evidence_files" in names

    evidence_dir = Path("evidence/phase10")
    d8 = json.loads((evidence_dir / "D8_drills_summary.json").read_text(encoding="utf-8"))
    assert d8["pass"] is True
    assert all(item["observed"]["pass"] for item in d8["drills"])

    d9 = json.loads((evidence_dir / "D9_internal_tools_validation.json").read_text(encoding="utf-8"))
    assert d9["pass"] is True
    assert all(item["pass"] and item["status"] == 200 for item in d9["checks"])
    assert (evidence_dir / "D9_permission_simulator_e2e.log").is_file()

    manifest = json.loads((evidence_dir / "evidence_manifest.json").read_text(encoding="utf-8"))
    assert datetime.fromisoformat(manifest["generated_at"]).tzinfo is not None
    assert manifest["source_revision"] is None or len(manifest["source_revision"]) == 40
    assert manifest["working_tree_clean"] is None or isinstance(manifest["working_tree_clean"], bool)
