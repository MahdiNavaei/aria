#!/usr/bin/env python3
"""Verify scenario layer integrity against a baseline SHA256 manifest."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    root = _project_root()
    manifest_path = root / "config" / "scenario_hashes.json"
    if not manifest_path.exists():
        sys.stdout.write("[ci] scenario integrity check failed: missing config/scenario_hashes.json\n")
        return 1

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        sys.stdout.write(f"[ci] scenario integrity check failed: invalid manifest ({exc})\n")
        return 1

    if not isinstance(manifest, dict) or not manifest:
        sys.stdout.write("[ci] scenario integrity check failed: empty manifest\n")
        return 1

    violations: list[str] = []
    for rel_path, expected in manifest.items():
        if not isinstance(rel_path, str) or not isinstance(expected, str):
            continue
        path = root / rel_path
        if not path.exists():
            violations.append(f"missing:{rel_path}")
            continue
        try:
            actual = _sha256_bytes(path.read_bytes())
        except OSError:
            violations.append(f"unreadable:{rel_path}")
            continue
        if actual != expected:
            violations.append(f"mismatch:{rel_path}:expected={expected}:actual={actual}")

    if violations:
        sys.stdout.write("[ci] scenario integrity check failed\n")
        for item in violations[:40]:
            sys.stdout.write(f"  - {item}\n")
        if len(violations) > 40:
            sys.stdout.write(f"  ... and {len(violations) - 40} more\n")
        return 1

    sys.stdout.write("[ci] scenario integrity check passed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

