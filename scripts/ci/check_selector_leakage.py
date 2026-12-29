#!/usr/bin/env python3
"""Fail CI if core/adapters contain selector leakage.

Scope decision: scan only:
  - src/aria/core/**
  - src/aria/adapters/**

This script is intentionally conservative and only flags explicit selector APIs.
"""

from __future__ import annotations

import sys
from pathlib import Path


FORBIDDEN_TOKENS = (
    "querySelector",
    "query_selector",
    "wait_for_selector",
    "xpath=",
    "css=",
)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _scan_file(path: Path) -> list[tuple[int, str]]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return []
    except OSError:
        return []
    hits: list[tuple[int, str]] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for token in FORBIDDEN_TOKENS:
            if token in line:
                hits.append((lineno, token))
    return hits


def main() -> int:
    root = _project_root()
    included_roots = (root / "src" / "aria" / "core", root / "src" / "aria" / "adapters")
    violations: list[str] = []

    for base in included_roots:
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file():
                continue
            for lineno, token in _scan_file(path):
                rel = path.relative_to(root).as_posix()
                violations.append(f"{rel}:{lineno}:{token}")

    if violations:
        sys.stdout.write("[ci] selector leakage check failed\n")
        for item in violations[:80]:
            sys.stdout.write(f"  - {item}\n")
        if len(violations) > 80:
            sys.stdout.write(f"  ... and {len(violations) - 80} more\n")
        return 1

    sys.stdout.write("[ci] selector leakage check passed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

