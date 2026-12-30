#!/usr/bin/env python3
"""Non-destructive capability smoke check."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _check_entrypoint(entrypoint: str) -> tuple[bool, str]:
    # The YAML contract is data, not permission to import arbitrary modules.
    # Check only the two trusted runtime entrypoints defined by this tool.
    try:
        if entrypoint == "aria.cli.main:cli":
            from aria.cli.main import cli
            target = cli
        elif entrypoint == "aria.hitl.timeout_worker:main":
            from aria.hitl.timeout_worker import main
            target = main
        else:
            return False, "entrypoint is not in the capability smoke allowlist"
    except Exception as exc:  # noqa: BLE001
        return False, f"entrypoint import failed: {exc}"
    if not callable(target):
        return False, "entrypoint is not callable"
    return True, "ok"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run non-destructive capability smoke checks")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    baseline_path = repo_root / "contracts/capability_guard/baseline.yml"
    baseline = _load_yaml(baseline_path)

    required_paths = [Path(p) for p in baseline.get("required_paths", [])]
    required_entrypoints = [str(p) for p in baseline.get("required_entrypoints", [])]

    missing_paths = [str(path.as_posix()) for path in required_paths if not (repo_root / path).exists()]

    entrypoint_results: list[dict[str, str]] = []
    for entrypoint in required_entrypoints:
        ok, detail = _check_entrypoint(entrypoint)
        entrypoint_results.append(
            {
                "entrypoint": entrypoint,
                "status": "ok" if ok else "error",
                "detail": detail,
            },
        )

    vendor_wrapper_paths = [
        "src/aria/adapters/browser/adapter.py",
        "src/aria/adapters/desktop/adapter.py",
        "src/aria/core/hand/executor.py",
    ]
    vendor_missing = [path for path in vendor_wrapper_paths if not (repo_root / path).exists()]
    payload = {
        "pass": not missing_paths and not vendor_missing and all(r["status"] == "ok" for r in entrypoint_results),
        "missing_paths": missing_paths,
        "vendor_wrapper_missing": vendor_missing,
        "entrypoints": entrypoint_results,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
