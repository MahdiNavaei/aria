from __future__ import annotations

import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


def _parse_last_json_blob(output: str) -> dict[str, Any]:
    """Parse the final full JSON payload from stdout that may include logs first."""

    for match in re.finditer(r"(?m)^[ \t]*\{", output):
        candidate = output[match.start() :].strip()
        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            return parsed
    raise AssertionError(f"No full JSON payload found in output:\n{output}")


def _copy_fixture_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)


def test_phase7_generate_baseline_hashes_and_replay_gate(tmp_path) -> None:
    root = tmp_path / "repo"
    (root / "evals" / "golden").mkdir(parents=True, exist_ok=True)
    _copy_fixture_tree(Path("evals/golden/traces"), root / "evals" / "golden" / "traces")
    shutil.copy2("evals/golden/baseline_manifest.json", root / "evals" / "golden" / "baseline_manifest.json")

    gen = subprocess.run(
        [
            sys.executable,
            "scripts/eval/generate_phase7_baseline.py",
            "--repo-root",
            str(root),
            "--manifest",
            "evals/golden/baseline_manifest.json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert gen.returncode == 0
    payload = _parse_last_json_blob(gen.stdout)
    assert payload["updated_items"] >= 1

    gate = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase7_deterministic_replay.py",
            "--repo-root",
            str(root),
            "--manifest",
            "evals/golden/baseline_manifest.json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert gate.returncode == 0
    gate_payload = _parse_last_json_blob(gate.stdout)
    assert gate_payload["pass"] is True


def test_phase7_eval_gate_script_runs_and_returns_json() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase7_eval_gates.py",
            "--repo-root",
            ".",
            "--changed-file",
            "src/aria/core/hand/executor.py",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode in {0, 1}
    payload = _parse_last_json_blob(proc.stdout)
    assert "checks" in payload
    assert payload["detected_subset"] in {"adapter", "policy", "graph", "learning", "golden", "fast"}


def test_phase7_eval_gate_requires_eval_case_on_learning_changes() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_phase7_eval_gates.py",
            "--repo-root",
            ".",
            "--changed-file",
            "contracts/learning_artifacts/promotion_policy.yml",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = _parse_last_json_blob(proc.stdout)
    check = next(item for item in payload["checks"] if item["name"] == "learning_eval_case_presence")
    assert check["pass"] is False
