#!/usr/bin/env python3
"""Detect forbidden governance/safety bypass markers in code."""

from __future__ import annotations

import sys
from pathlib import Path

FORBIDDEN = (
    "GOVERNANCE_BYPASS",
    "SAFETY_BYPASS",
    "TRUST_OVERRIDE",
    "FORCE_PRODUCTION_SKIP",
    "ALLOW_UNSAFE_EXECUTION",
)

INCLUDED_ROOTS = (
    "src",
    "tests",
    "scripts",
)

EXCLUDED_PATH_MARKERS = (
    "/vendor/",
    "/node_modules/",
    "/build/",
    "/.venv/",
    "/.next/",
    "/docs/",
)

EXCLUDED_FILES = {
    "scripts/ci/check_forbidden_strings.py",
    "scripts/ci/check-forbidden-strings.sh",
}


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _is_excluded(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).as_posix().lower()
    if rel in EXCLUDED_FILES:
        return True
    normalized = f"/{rel}/"
    return any(marker in normalized for marker in EXCLUDED_PATH_MARKERS)


def main() -> int:
    """Run forbidden-string checks and return process status."""
    root = _project_root()
    violations: list[str] = []

    for root_name in INCLUDED_ROOTS:
        base = root / root_name
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or _is_excluded(path, root):
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            violations.extend(f"{path}:{token}" for token in FORBIDDEN if token in text)

    if violations:
        sys.stdout.write("[ci] forbidden string check failed\n")
        for item in violations:
            sys.stdout.write(f"  - {item}\n")
        return 1

    sys.stdout.write("[ci] forbidden string check passed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
