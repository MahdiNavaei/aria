#!/usr/bin/env python3
"""Generate lightweight SBOM artifact for CI evidence."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import re


def _parse_requirements(path: Path) -> list[str]:
    if not path.exists():
        return []
    packages: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("-r"):
            continue
        packages.append(stripped)
    return packages


def _normalize_package(spec: str) -> tuple[str, str | None]:
    match = re.match(r"^([A-Za-z0-9_.-]+)(==|>=|<=|~=|>|<)?(.+)?$", spec)
    if not match:
        return spec, None
    name = match.group(1)
    version = (match.group(3) or "").strip() or None
    return name, version


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate simple SBOM JSON")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="outputs/security/sbom.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    specs = []
    specs.extend(_parse_requirements(repo_root / "requirements.txt"))
    specs.extend(_parse_requirements(repo_root / "requirements-dev.txt"))

    seen: set[str] = set()
    components = []
    for spec in specs:
        name, version = _normalize_package(spec)
        key = f"{name}:{version or ''}"
        if key in seen:
            continue
        seen.add(key)
        components.append(
            {
                "name": name,
                "version": version,
                "purl": f"pkg:pypi/{name}{'@' + version if version else ''}",
            },
        )

    payload = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": "urn:uuid:aria-phase4-sbom",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(UTC).isoformat(),
            "component": {"name": "aria", "type": "application"},
        },
        "components": components,
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"pass": True, "out": str(out_path.relative_to(repo_root)), "components": len(components)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

