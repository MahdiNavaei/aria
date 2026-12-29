#!/usr/bin/env python3
"""Validate vendor source pinning contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check vendor source pinning contract")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument(
        "--contract",
        default="contracts/supply_chain/vendor_sources.yml",
        help="Vendor source contract path",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    contract_path = (repo_root / args.contract).resolve()
    contract = _load_yaml(contract_path)
    vendors = contract.get("vendors", []) if isinstance(contract.get("vendors"), list) else []

    issues: list[str] = []
    checked: list[dict[str, Any]] = []
    for item in vendors:
        if not isinstance(item, dict):
            issues.append("vendor entry must be object")
            continue
        name = str(item.get("name") or "").strip() or "unknown"
        path = repo_root / str(item.get("path") or "")
        source_url = str(item.get("source_url") or "").strip()
        pinned_ref = str(item.get("pinned_ref") or "").strip()
        checksum = str(item.get("checksum") or "").strip()

        if not path.exists():
            issues.append(f"{name}: path_missing:{path}")
        if not source_url.startswith("https://"):
            issues.append(f"{name}: source_url_not_https")
        if not pinned_ref:
            issues.append(f"{name}: pinned_ref_missing")
        if not checksum:
            issues.append(f"{name}: checksum_missing")

        checked.append(
            {
                "name": name,
                "path": str(path.relative_to(repo_root)) if path.exists() else str(path),
                "source_url": source_url,
                "pinned_ref": pinned_ref,
                "checksum": checksum,
            },
        )

    payload = {
        "pass": len(issues) == 0,
        "contract": str(contract_path.relative_to(repo_root)) if contract_path.exists() else str(contract_path),
        "vendors_checked": len(checked),
        "issues": issues,
        "vendors": checked,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

