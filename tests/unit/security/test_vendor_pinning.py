import json
from pathlib import Path
import subprocess
import sys

from scripts.ci.check_vendor_pinning import check_contract


def _write_contract(root: Path, vendors: list[dict[str, str]]) -> Path:
    import yaml

    contract = root / "contracts" / "supply_chain" / "vendor_sources.yml"
    contract.parent.mkdir(parents=True)
    contract.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "vendors": vendors,
                "policy": {
                    "require_https_source": True,
                    "require_full_commit_pin": True,
                    "reject_duplicate_source_url": True,
                    "require_runtime_snapshot": False,
                },
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    return contract


def _vendor(
    name: str = "sample",
    path: str = "vendor/sample",
    pin: str = "a" * 40,
) -> dict[str, str]:
    return {
        "name": name,
        "path": path,
        "source_url": f"https://example.com/{name}.git",
        "pinned_ref": pin,
        "pin_type": "git_commit_sha1",
        "materialization": "on_demand",
    }


def test_source_pin_passes_without_claiming_runtime_ready(tmp_path: Path) -> None:
    contract = _write_contract(tmp_path, [_vendor()])
    result = check_contract(tmp_path, contract)
    assert result["pass"] is True
    assert result["source_contract_pass"] is True
    assert result["runtime_ready"] is False
    assert result["vendors"][0]["runtime_snapshot"] == "missing"


def test_required_missing_runtime_snapshot_fails_separately(tmp_path: Path) -> None:
    contract = _write_contract(tmp_path, [_vendor()])
    result = check_contract(tmp_path, contract, require_materialized=True)
    assert result["pass"] is False
    assert result["source_contract_pass"] is True
    assert result["runtime_ready"] is False
    assert "sample:runtime_snapshot_missing" in result["issues"]


def test_matching_runtime_marker_is_ready_but_stale_marker_is_not(tmp_path: Path) -> None:
    vendor_path = tmp_path / "vendor" / "sample"
    vendor_path.mkdir(parents=True)
    pin = "b" * 40
    marker = vendor_path / "UPSTREAM_VERSION.md"
    marker.write_text(f"- Commit: {pin}\n", encoding="utf-8")
    contract = _write_contract(tmp_path, [_vendor(pin=pin)])
    result = check_contract(tmp_path, contract, require_materialized=True)
    assert result["pass"] is True
    assert result["runtime_ready"] is True

    marker.write_text(f"- Commit: {'c' * 40}\n", encoding="utf-8")
    stale = check_contract(tmp_path, contract, require_materialized=True)
    assert stale["pass"] is False
    assert stale["vendors"][0]["runtime_snapshot"] == "stale_pin"


def test_unpinned_or_duplicate_contract_fails_closed(tmp_path: Path) -> None:
    first = _vendor()
    first["pinned_ref"] = "main"
    second = _vendor(name="second", path="vendor/sample")
    second["source_url"] = first["source_url"]
    contract = _write_contract(tmp_path, [first, second])
    result = check_contract(tmp_path, contract)
    assert result["pass"] is False
    assert any("pinned_ref_not_full_commit_sha1" in issue for issue in result["issues"])
    assert any("duplicate_source_url" in issue for issue in result["issues"])
    assert any("duplicate_path" in issue for issue in result["issues"])


def test_cli_reports_source_and_runtime_status(tmp_path: Path) -> None:
    contract = _write_contract(tmp_path, [_vendor()])
    completed = subprocess.run(
        [
            sys.executable,
            "scripts/ci/check_vendor_pinning.py",
            "--repo-root",
            str(tmp_path),
            "--contract",
            str(contract.relative_to(tmp_path)),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    payload = json.loads(completed.stdout)
    assert completed.returncode == 0
    assert payload["source_contract_pass"] is True
    assert payload["runtime_ready"] is False


def test_required_materialization_policy_fails_when_checkout_is_absent(tmp_path: Path) -> None:
    vendor = _vendor()
    vendor["materialization"] = "required"
    contract = _write_contract(tmp_path, [vendor])
    result = check_contract(tmp_path, contract)
    assert result["source_contract_pass"] is True
    assert result["runtime_ready"] is False
    assert result["pass"] is False
    assert "sample:runtime_snapshot_missing" in result["issues"]


def test_unknown_materialization_mode_is_rejected(tmp_path: Path) -> None:
    vendor = _vendor()
    vendor["materialization"] = "sometimes"
    contract = _write_contract(tmp_path, [vendor])
    result = check_contract(tmp_path, contract)
    assert result["source_contract_pass"] is False
    assert any("materialization_must_be_on_demand_or_required" in issue for issue in result["issues"])
