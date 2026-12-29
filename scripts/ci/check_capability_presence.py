#!/usr/bin/env python3
"""Guard against accidental capability deletions."""

from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path
from typing import Any

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _load_scripts(repo_root: Path) -> set[str]:
    pyproject = repo_root / "pyproject.toml"
    if not pyproject.exists():
        return set()
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    scripts = data.get("project", {}).get("scripts", {})
    return {str(value) for value in scripts.values()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check presence of baseline capabilities")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    baseline = _load_yaml(repo_root / "contracts/capability_guard/baseline.yml")
    exceptions = _load_yaml(repo_root / "contracts/capability_guard/exceptions.yml")
    allowed_exceptions = set(str(item) for item in exceptions.get("exceptions", []))

    missing_paths: list[str] = []
    for raw_path in baseline.get("required_paths", []):
        path = str(raw_path)
        if path in allowed_exceptions:
            continue
        if not (repo_root / path).exists():
            missing_paths.append(path)

    available_entrypoints = _load_scripts(repo_root)
    missing_entrypoints = [
        entrypoint
        for entrypoint in baseline.get("required_entrypoints", [])
        if str(entrypoint) not in available_entrypoints and str(entrypoint) not in allowed_exceptions
    ]

    payload = {
        "pass": not missing_paths and not missing_entrypoints,
        "missing_paths": missing_paths,
        "missing_entrypoints": missing_entrypoints,
        "exceptions": sorted(allowed_exceptions),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

