from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml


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


@pytest.mark.parametrize(
    ("score", "expected_reason"),
    [
        (6.5, None),
        (5.0, None),
        (4.9, "below_min_score"),
        (None, "missing_scorecard_score"),
        ("nan", "invalid_scorecard_score"),
        ("inf", "invalid_scorecard_score"),
        (11, "invalid_scorecard_score"),
        (True, "invalid_scorecard_score"),
    ],
)
def test_phase5_scorecard_script_fixture(tmp_path, score, expected_reason) -> None:
    # Synthetic data exists only in this test's temporary directory, never in the release contract.
    repo_root = Path(__file__).resolve().parents[3]
    contract = tmp_path / "contract.yml"
    contract.write_text(
        yaml.safe_dump({"vendors": [{"name": "synthetic-test-vendor", "scorecard_score": score}]})
    )
    proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts/ci/check_openssf_scorecard.py"),
            "--repo-root",
            str(tmp_path),
            "--contract",
            "contract.yml",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    payload = json.loads(proc.stdout)
    assert (proc.returncode == 0) is (expected_reason is None)
    assert payload["pass"] is (expected_reason is None)
    if expected_reason:
        assert payload["failures"][0]["reason"] == expected_reason


def test_scorecard_empty_contract_fails_closed(tmp_path) -> None:
    repo_root = Path(__file__).resolve().parents[3]
    proc = subprocess.run(
        [
            sys.executable,
            str(repo_root / "scripts/ci/check_openssf_scorecard.py"),
            "--repo-root",
            str(tmp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert json.loads(proc.stdout)["failures"] == [
        {"name": "contract", "reason": "missing_vendor_records"}
    ]


def test_vendor_scorecard_evidence_matrix_matches_pins() -> None:
    repo_root = Path(__file__).resolve().parents[3]
    contract = yaml.safe_load(
        (repo_root / "contracts/supply_chain/vendor_sources.yml").read_text(encoding="utf-8")
    )
    workflow = yaml.safe_load(
        (repo_root / ".github/workflows/vendor_scorecard_evidence.yml").read_text(
            encoding="utf-8"
        )
    )
    expected = {
        (vendor["name"], vendor["source_url"].removeprefix("https://github.com/"),
         vendor["pinned_ref"])
        for vendor in contract["vendors"]
    }
    actual = [
        (entry["vendor"], entry["repo"], entry["commit"])
        for entry in workflow["jobs"]["scan"]["strategy"]["matrix"]["include"]
    ]
    assert len(actual) == len(set(actual))
    assert set(actual) == expected
    assert workflow["permissions"] == {"contents": "read"}
