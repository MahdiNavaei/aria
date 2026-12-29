from __future__ import annotations

from pathlib import Path

import yaml

from scripts.ci.check_yaml_duplicate_keys import (
    discover_project_yaml_files,
    find_duplicate_keys,
    find_duplicate_keys_text,
    scan_yaml_files,
)


def test_synthetic_duplicate_key_is_rejected() -> None:
    findings = find_duplicate_keys_text(
        """
root:
  value: 1
  nested:
    enabled: true
  nested:
    enabled: false
""",
    )

    assert len(findings) == 1
    assert findings[0].path == "root.nested"
    assert findings[0].first_line < findings[0].duplicate_line


def test_unique_yaml_has_no_findings() -> None:
    findings = find_duplicate_keys_text(
        """
root:
  value: 1
  nested:
    enabled: true
""",
    )

    assert findings == []


def test_current_data_governance_has_no_duplicate_deletion_mapping() -> None:
    repo_root = Path(__file__).resolve().parents[3]

    findings = find_duplicate_keys(repo_root / "config" / "data_governance.yaml")
    payload = yaml.safe_load(
        (repo_root / "config" / "data_governance.yaml").read_text(encoding="utf-8"),
    )
    deletion = payload["data_governance"]["deletion"]

    assert findings == []
    assert deletion == {
        "hard_delete_enabled": True,
        "logical_delete_enabled": True,
        "redaction_enabled": True,
        "secure_wipe_enabled": False,
        "require_confirmation": True,
        "grace_period_days": 7,
    }


def test_all_mode_discovers_scoped_yaml_and_finds_duplicates(tmp_path) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "contracts").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / "config" / "clean.yaml").write_text("root:\n  enabled: true\n", encoding="utf-8")
    (tmp_path / "contracts" / "duplicate.yml").write_text(
        "root:\n  value: 1\n  value: 2\n",
        encoding="utf-8",
    )
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text(
        "name: ci\n",
        encoding="utf-8",
    )
    (tmp_path / "root.yaml").write_text("version: 1\n", encoding="utf-8")

    paths = discover_project_yaml_files(tmp_path)
    findings = scan_yaml_files(paths)

    assert len(paths) == 4
    assert len(findings) == 1
    duplicate = next(iter(findings.values()))
    assert duplicate[0].path == "root.value"


def test_all_mode_passes_clean_scoped_fixtures(tmp_path) -> None:
    (tmp_path / "config").mkdir()
    (tmp_path / "contracts").mkdir()
    (tmp_path / "config" / "clean.yaml").write_text("root:\n  enabled: true\n", encoding="utf-8")
    (tmp_path / "contracts" / "clean.yml").write_text("version: 1\n", encoding="utf-8")

    assert scan_yaml_files(discover_project_yaml_files(tmp_path)) == {}
