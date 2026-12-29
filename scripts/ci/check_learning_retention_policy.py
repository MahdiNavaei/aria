#!/usr/bin/env python3
"""Validate learning artifacts retention policy contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


def main() -> int:
    parser = argparse.ArgumentParser(description="Check learning retention policy")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    policy_path = repo_root / "contracts" / "learning_artifacts" / "retention_policy.yml"
    if not policy_path.exists():
        payload = {"pass": False, "error": f"missing policy: {policy_path}"}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    policy = yaml.safe_load(policy_path.read_text(encoding="utf-8")) or {}
    errors: list[str] = []
    for tier in ("hot", "warm", "archive"):
        block = policy.get(tier)
        if not isinstance(block, dict):
            errors.append(f"missing tier: {tier}")
            continue
        ttl = int(block.get("ttl_days", 0) or 0)
        if ttl <= 0:
            errors.append(f"invalid ttl_days for {tier}")
    hot_ttl = int((policy.get("hot") or {}).get("ttl_days", 0) or 0)
    warm_ttl = int((policy.get("warm") or {}).get("ttl_days", 0) or 0)
    archive_ttl = int((policy.get("archive") or {}).get("ttl_days", 0) or 0)
    if not (hot_ttl < warm_ttl < archive_ttl):
        errors.append("ttl ordering must satisfy hot < warm < archive")
    payload = {
        "pass": len(errors) == 0,
        "policy": str(policy_path.relative_to(repo_root)),
        "errors": errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

