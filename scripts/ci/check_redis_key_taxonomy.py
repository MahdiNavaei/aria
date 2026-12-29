#!/usr/bin/env python3
"""Validate Redis key taxonomy coverage and policy fields."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml


_PREFIX_USAGE_PATTERN = re.compile(r'_prefix\("([a-zA-Z0-9_:-]+)"')
_REQUIRED_FIELDS = {
    "key_family",
    "prefix",
    "owner_subsystem",
    "ttl_required",
    "retention_strategy",
    "contains_pii",
}


def _load_yaml(path: Path) -> dict[str, Any]:
    content = yaml.safe_load(path.read_text(encoding="utf-8"))
    return content if isinstance(content, dict) else {}


def _extract_used_families(paths: list[Path]) -> set[str]:
    families: set[str] = set()
    for path in paths:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for match in _PREFIX_USAGE_PATTERN.findall(text):
            families.add(str(match))
    return families


def _extract_config_prefix_families(config_path: Path) -> set[str]:
    if not config_path.exists():
        return set()
    pattern = re.compile(r'"([a-zA-Z0-9_:-]+)"\s*:\s*"')
    text = config_path.read_text(encoding="utf-8")
    return {match for match in pattern.findall(text)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Redis key taxonomy coverage")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    taxonomy_path = repo_root / "contracts/redis/key_taxonomy.yml"
    if not taxonomy_path.exists():
        print(json.dumps({"pass": False, "error": "missing contracts/redis/key_taxonomy.yml"}, indent=2))
        return 1

    taxonomy = _load_yaml(taxonomy_path)
    rows = taxonomy.get("families", [])
    if not isinstance(rows, list):
        rows = []

    metadata_issues: list[str] = []
    declared_families: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            metadata_issues.append("invalid_family_row_type")
            continue
        missing = sorted(field for field in _REQUIRED_FIELDS if field not in row)
        if missing:
            metadata_issues.append(f"{row.get('key_family', 'unknown')}:missing_{','.join(missing)}")
        family = str(row.get("key_family") or "").strip()
        if family:
            declared_families.add(family)

    used_families = _extract_used_families(
        [repo_root / "src/aria/adapters/redis/state_store.py"],
    )
    config_families = _extract_config_prefix_families(repo_root / "src/aria/config/redis.py")

    missing_from_taxonomy = sorted((used_families | config_families) - declared_families)
    payload = {
        "pass": not missing_from_taxonomy and not metadata_issues,
        "used_families": sorted(used_families),
        "config_families": sorted(config_families),
        "declared_families": sorted(declared_families),
        "missing_from_taxonomy": missing_from_taxonomy,
        "metadata_issues": metadata_issues,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
