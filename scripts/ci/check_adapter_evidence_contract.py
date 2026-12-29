#!/usr/bin/env python3
"""Static/dynamic adapter evidence contract gate for Phase5."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify adapter evidence contract wiring")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    executor_path = repo_root / "src" / "aria" / "core" / "hand" / "executor.py"
    evidence_path = repo_root / "src" / "aria" / "core" / "hand" / "evidence_pack.py"

    errors: list[str] = []
    if not executor_path.exists():
        errors.append("missing:executor")
    if not evidence_path.exists():
        errors.append("missing:evidence_pack_module")

    if executor_path.exists():
        text = executor_path.read_text(encoding="utf-8")
        if "ensure_adapter_result_contract(" not in text:
            errors.append("missing:adapter_contract_enforcement")
        if "build_execution_evidence_pack(" not in text:
            errors.append("missing:evidence_pack_builder_usage")

    if evidence_path.exists():
        text = evidence_path.read_text(encoding="utf-8")
        for token in ("intent", "before_state", "parameters", "outcome", "evidence_hash"):
            if token not in text:
                errors.append(f"missing:evidence_field_token:{token}")

    payload = {
        "pass": len(errors) == 0,
        "errors": errors,
        "checked": {
            "executor": str(executor_path.relative_to(repo_root)) if executor_path.exists() else str(executor_path),
            "evidence": str(evidence_path.relative_to(repo_root)) if evidence_path.exists() else str(evidence_path),
        },
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
