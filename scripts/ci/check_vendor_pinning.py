#!/usr/bin/env python3
"""Validate immutable vendor source pins and report local checkout readiness."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

_COMMIT_SHA1 = re.compile(r"^[0-9a-f]{40}$")
_MARKER_COMMIT = re.compile(r"^- Commit: ([0-9a-f]{40})$", re.MULTILINE)


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(f"contract_missing:{path}")
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("contract_must_be_mapping")
    return payload


def _relative_path(repo_root: Path, raw_path: str) -> tuple[Path | None, str | None]:
    candidate = Path(raw_path)
    if candidate.is_absolute() or not raw_path or ".." in candidate.parts:
        return None, "path_must_be_repo_relative"
    resolved = (repo_root / candidate).resolve()
    try:
        resolved.relative_to(repo_root)
    except ValueError:
        return None, "path_escapes_repo"
    return resolved, None


def _snapshot_status(path: Path, pinned_ref: str) -> tuple[str, bool]:
    if not path.is_dir():
        return "missing", False
    marker = path / "UPSTREAM_VERSION.md"
    if not marker.is_file():
        return ("extension_only" if (path / "aria_extensions").is_dir() else "unmaterialized"), False
    match = _MARKER_COMMIT.search(marker.read_text(encoding="utf-8", errors="replace"))
    if not match:
        return "marker_invalid", False
    if match.group(1) != pinned_ref:
        return "stale_pin", False
    return "materialized_at_pin", True


def check_contract(
    repo_root: Path,
    contract_path: Path,
    *,
    require_materialized: bool = False,
) -> dict[str, Any]:
    repo_root = repo_root.resolve()
    issues: list[str] = []
    try:
        contract = _load_yaml(contract_path)
    except (OSError, ValueError, yaml.YAMLError) as exc:
        return {
            "pass": False,
            "source_contract_pass": False,
            "runtime_ready": False,
            "contract": str(contract_path),
            "vendors_checked": 0,
            "issues": [str(exc)],
            "vendors": [],
        }

    if contract.get("version") != 1:
        issues.append("contract_version_invalid")
    vendors = contract.get("vendors")
    if not isinstance(vendors, list) or not vendors:
        issues.append("vendors_must_be_nonempty_list")
        vendors = []

    policy = contract.get("policy") if isinstance(contract.get("policy"), dict) else {}
    require_https = bool(policy.get("require_https_source", True))
    require_full_pin = bool(policy.get("require_full_commit_pin", True))
    reject_duplicate_source = bool(policy.get("reject_duplicate_source_url", True))
    require_snapshot = bool(require_materialized or policy.get("require_runtime_snapshot", False))
    checked: list[dict[str, Any]] = []
    names: set[str] = set()
    paths: set[str] = set()
    sources: set[str] = set()
    runtime_ready = True

    for index, item in enumerate(vendors):
        if not isinstance(item, dict):
            issues.append(f"vendor[{index}]:entry_must_be_object")
            continue
        name = str(item.get("name") or "").strip()
        source_url = str(item.get("source_url") or "").strip()
        pinned_ref = str(item.get("pinned_ref") or "").strip().lower()
        pin_type = str(item.get("pin_type") or "").strip()
        raw_path = str(item.get("path") or "").strip()
        materialization = str(item.get("materialization") or "").strip()
        item_issues: list[str] = []
        if materialization not in {"on_demand", "required"}:
            item_issues.append("materialization_must_be_on_demand_or_required")

        if not name:
            item_issues.append("name_missing")
            name = f"vendor[{index}]"
        elif name in names:
            item_issues.append("duplicate_name")
        names.add(name)

        parsed_url = urlsplit(source_url)
        if require_https and (parsed_url.scheme != "https" or not parsed_url.netloc):
            item_issues.append("source_url_not_https")
        if reject_duplicate_source and source_url in sources:
            item_issues.append("duplicate_source_url")
        sources.add(source_url)

        if not pinned_ref:
            item_issues.append("pinned_ref_missing")
        elif require_full_pin and not _COMMIT_SHA1.fullmatch(pinned_ref):
            item_issues.append("pinned_ref_not_full_commit_sha1")
        if pin_type != "git_commit_sha1":
            item_issues.append("pin_type_must_be_git_commit_sha1")

        vendor_path, path_error = _relative_path(repo_root, raw_path)
        if path_error:
            item_issues.append(path_error)
            snapshot = "invalid_path"
            materialized = False
        else:
            normalized_path = str(vendor_path.relative_to(repo_root))
            if normalized_path in paths:
                item_issues.append("duplicate_path")
            paths.add(normalized_path)
            snapshot, materialized = _snapshot_status(vendor_path, pinned_ref)

        item_requires_snapshot = require_snapshot or materialization == "required"
        if not materialized:
            runtime_ready = False
            if item_requires_snapshot:
                item_issues.append(f"runtime_snapshot_{snapshot}")

        for issue in item_issues:
            issues.append(f"{name}:{issue}")
        checked.append(
            {
                "name": name,
                "path": raw_path,
                "source_url": source_url,
                "pinned_ref": pinned_ref,
                "pin_type": pin_type,
                "materialization": materialization,
                "source_pin_valid": not any(
                    issue in item_issues
                    for issue in (
                        "name_missing",
                        "duplicate_name",
                        "source_url_not_https",
                        "duplicate_source_url",
                        "pinned_ref_missing",
                        "pinned_ref_not_full_commit_sha1",
                        "pin_type_must_be_git_commit_sha1",
                        "path_must_be_repo_relative",
                        "path_escapes_repo",
                        "duplicate_path",
                        "materialization_must_be_on_demand_or_required",
                    )
                ),
                "runtime_snapshot": snapshot,
                "runtime_snapshot_ready": materialized,
            },
        )

    source_issues = [issue for issue in issues if not issue.startswith("runtime_snapshot_") and ":runtime_snapshot_" not in issue]
    source_contract_pass = not source_issues
    return {
        "pass": not issues,
        "source_contract_pass": source_contract_pass,
        "runtime_ready": runtime_ready,
        "materialization_required": require_snapshot,
        "contract": str(contract_path),
        "vendors_checked": len(checked),
        "issues": issues,
        "vendors": checked,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Check vendor source pins and optional runtime snapshots")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--contract", default="contracts/supply_chain/vendor_sources.yml", help="Vendor source contract path")
    parser.add_argument(
        "--require-materialized",
        action="store_true",
        help="Fail when any pinned upstream checkout is absent or does not match its marker",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    contract_path = (repo_root / args.contract).resolve()
    payload = check_contract(repo_root, contract_path, require_materialized=args.require_materialized)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
