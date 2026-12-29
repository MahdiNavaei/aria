#!/usr/bin/env python3
"""Detect dangerous safety/governance bypass patterns in source code."""

from __future__ import annotations

import re
import sys
from pathlib import Path

PATTERNS = {
    r"get_safety_gate\(\)\.disable\(": "Direct safety gate disable in production code",
    r"override_safety\s*=\s*True": "Safety override flag enabled",
    r"bypass_policy\s*=\s*True": "Policy bypass flag enabled",
    r"force_trust_level\s*=\s*True": "Trust force override enabled",
    r"allow_unsafe_execution\s*=\s*True": "Unsafe execution override enabled",
}

EXCLUDED_PARTS = {
    "tests",
    "__pycache__",
}


def _echo(message: str) -> None:
    sys.stdout.write(f"{message}\n")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED_PARTS for part in path.parts)


def main() -> int:
    """Run static checks for explicit safety bypass patterns."""
    root = _project_root()
    src_root = root / "src" / "aria"
    violations: list[str] = []

    for file_path in src_root.rglob("*.py"):
        if _is_excluded(file_path):
            continue
        text = file_path.read_text(encoding="utf-8")
        for pattern, message in PATTERNS.items():
            for match in re.finditer(pattern, text):
                line = text.count("\n", 0, match.start()) + 1
                violations.append(f"{file_path}:{line} {message}")

    if violations:
        _echo("[ci] safety bypass patterns detected:")
        for item in violations:
            _echo(f"  - {item}")
        return 1

    _echo("[ci] no safety bypass patterns found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
