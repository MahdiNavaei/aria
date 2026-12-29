#!/usr/bin/env python3
"""Fail CI if core/adapters contain forbidden domain/product hardcoding.

Scope decision: scan only:
  - src/aria/core/**
  - src/aria/adapters/**

Exclude scenario/tests/scripts per mandate.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("digikala", re.compile(r"digikala", re.IGNORECASE)),
    # Avoid false positives (e.g. HS256). Require non-alnum boundaries around s25.
    ("s25", re.compile(r"(?i)(?<![a-z0-9])s25(?![a-z0-9])")),
    ("galaxy_s25_ultra", re.compile(r"(?i)galaxy\\s*s25\\s*ultra")),
    ("vietnam_pack_fa", re.compile(r"پک\\s*ویتنام")),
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
        for name, pattern in FORBIDDEN_PATTERNS:
            if pattern.search(line):
                hits.append((lineno, name))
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
            for lineno, name in _scan_file(path):
                rel = path.relative_to(root).as_posix()
                violations.append(f"{rel}:{lineno}:{name}")

    if violations:
        sys.stdout.write("[ci] domain hardcoding check failed\n")
        for item in violations[:80]:
            sys.stdout.write(f"  - {item}\n")
        if len(violations) > 80:
            sys.stdout.write(f"  ... and {len(violations) - 80} more\n")
        return 1

    sys.stdout.write("[ci] domain hardcoding check passed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

