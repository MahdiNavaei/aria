from __future__ import annotations

from pathlib import Path
import re

import yaml


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _find_doc(root: Path, relative: str) -> Path:
    candidates = [root / relative, root / relative.replace("docs/", "Docs/")]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def test_required_phase0_docs_exist() -> None:
    root = _repo_root()
    required = [
        _find_doc(root, "docs/schema-governance.md"),
        _find_doc(root, "docs/trace-and-baggage-policy.md"),
        _find_doc(root, "docs/repo-rulesets.md"),
        _find_doc(root, "docs/ci-required-checks.md"),
        _find_doc(root, "docs/schema-changes/TEMPLATE.md"),
    ]
    for path in required:
        assert path.exists(), f"missing required doc: {path}"


def test_required_check_names_match_workflow_jobs() -> None:
    root = _repo_root()
    workflow_path = root / ".github/workflows/phase0_release_gates.yml"
    workflow = yaml.safe_load(workflow_path.read_text(encoding="utf-8"))
    jobs = workflow.get("jobs", {})
    workflow_names = {str(config.get("name", "")).strip() for config in jobs.values() if isinstance(config, dict)}
    expected = {
        "phase0/schema_governance_check",
        "phase0/topic_ownership_check",
        "phase0/capability_guard",
        "phase0/master_report_evidence_gate",
    }
    assert expected.issubset(workflow_names)

    checks_doc = _find_doc(root, "docs/ci-required-checks.md").read_text(encoding="utf-8")
    for name in sorted(expected):
        assert name in checks_doc


def test_repo_ruleset_paths_point_to_real_locations() -> None:
    root = _repo_root()
    content = _find_doc(root, "docs/repo-rulesets.md").read_text(encoding="utf-8")
    path_pattern = re.compile(r"`([^`]+)`")
    matches = path_pattern.findall(content)
    # Only enforce concrete repository paths (contains slash and not wildcard-only literal).
    concrete_prefixes = ("docs/", "contracts/", "src/", ".github/", "scripts/")
    concrete = [
        item
        for item in matches
        if "/" in item and "*" not in item and item.startswith(concrete_prefixes)
    ]
    for rel in concrete:
        assert (root / rel).exists(), f"referenced path does not exist: {rel}"
