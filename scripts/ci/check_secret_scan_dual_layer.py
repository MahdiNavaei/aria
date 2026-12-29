#!/usr/bin/env python3
"""Dual-layer secret scan: diff-level + full-repo safety scan."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess

_PATTERNS = [
    ("openai_key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key", re.compile(r"-----BEGIN (RSA|OPENSSH|EC) PRIVATE KEY-----")),
]
_EXT_ALLOW = {".py", ".md", ".yaml", ".yml", ".json", ".toml", ".env", ".txt", ""}
_TOP_LEVEL_ALLOW = {"src", "config", "scripts", "contracts", ".github"}


def _scan_file(path: Path) -> list[dict[str, str]]:
    findings: list[dict[str, str]] = []
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return findings
    for code, pattern in _PATTERNS:
        if pattern.search(text):
            findings.append({"file": str(path), "code": code})
    return findings


def _git_diff_files(repo_root: Path) -> list[Path]:
    proc = subprocess.run(
        ["git", "diff", "--name-only", "HEAD"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    files: list[Path] = []
    for line in proc.stdout.splitlines():
        rel = line.strip()
        if not rel:
            continue
        p = repo_root / rel
        if p.exists():
            files.append(p)
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description="Run dual-layer secret scan")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    diff_targets: list[Path] = []
    for candidate in _git_diff_files(repo_root):
        if candidate.suffix.lower() not in _EXT_ALLOW:
            continue
        rel = candidate.relative_to(repo_root)
        if rel.parts and rel.parts[0] not in _TOP_LEVEL_ALLOW:
            continue
        diff_targets.append(candidate)

    diff_findings: list[dict[str, str]] = []
    for path in diff_targets:
        diff_findings.extend(_scan_file(path))

    full_findings: list[dict[str, str]] = []
    for path in repo_root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(repo_root)
        if rel.parts and rel.parts[0] not in _TOP_LEVEL_ALLOW:
            continue
        if any(part in {".git", ".venv", "vendor", "outputs", "node_modules"} for part in path.parts):
            continue
        if path.suffix.lower() not in _EXT_ALLOW:
            continue
        full_findings.extend(_scan_file(path))

    payload = {
        "pass": len(diff_findings) == 0 and len(full_findings) == 0,
        "diff_scanned": len(diff_targets),
        "diff_findings": diff_findings,
        "full_findings": full_findings,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
