#!/usr/bin/env python3
"""Detect hard-coded trace identifiers in source files."""

from __future__ import annotations

import re
import sys
from pathlib import Path

TRACE_ID_PATTERN = re.compile(r"trace_id\s*[:=]\s*[\"'](trace-|test-|debug-)")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _iter_candidates(root: Path, args: list[str]) -> list[Path]:
    if args:
        out: list[Path] = []
        for raw in args:
            p = Path(raw)
            if not p.is_absolute():
                p = root / p
            if p.is_file() and p.suffix == ".py" and (root / "src" / "aria") in p.parents:
                out.append(p)
        return sorted(set(out))
    return sorted((root / "src" / "aria").rglob("*.py"))


def main() -> int:
    """Run trace-id checks and return process status."""
    root = _project_root()
    files = _iter_candidates(root, sys.argv[1:])
    violations: list[str] = []

    for path in files:
        text = path.read_text(encoding="utf-8-sig")
        for idx, line in enumerate(text.splitlines(), start=1):
            if TRACE_ID_PATTERN.search(line):
                violations.append(f"{path}:{idx}:{line.strip()}")

    if violations:
        sys.stdout.write("[ci] trace_id checks failed\n")
        for item in violations:
            sys.stdout.write(f"  - {item}\n")
        return 1

    sys.stdout.write("[ci] trace_id checks passed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
