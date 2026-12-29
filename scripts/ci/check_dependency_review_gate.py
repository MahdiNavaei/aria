#!/usr/bin/env python3
"""Verify dependency review gate is wired in workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Check dependency review gate wiring")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument(
        "--workflow",
        default=".github/workflows/phase5_tooling_sandbox_gates.yml",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    workflow = (repo_root / args.workflow).resolve()

    errors: list[str] = []
    if not workflow.exists():
        errors.append("missing:workflow")
        text = ""
    else:
        text = workflow.read_text(encoding="utf-8")
    if "dependency-review-action" not in text:
        errors.append("missing:dependency_review_action")

    payload = {
        "pass": len(errors) == 0,
        "workflow": str(workflow),
        "errors": errors,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
