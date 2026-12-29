#!/usr/bin/env python3
"""Fail CI when raw PII/secrets appear in fixtures/log artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any
from uuid import UUID


_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("api_key", re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*[^\s\]\}\"']+")),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone", re.compile(r"\b(?:\+?\d{1,3}[ -]?)?(?:\d[ -]?){9,12}\b")),
    ("private_key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
)
_ALLOWED_EXTENSIONS = {".json", ".jsonl", ".log", ".txt", ".csv"}
_SKIP_DIRS = {"__pycache__", ".pytest_cache", ".ruff_cache", ".git"}
_SAFE_IDENTIFIER_KEYS = {
    "run_id",
    "trace_id",
    "session_id",
    "event_id",
    "correlation_id",
    "causation_id",
    "operation_id",
    "action_id",
    "idempotency_key",
}


def _iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    if not root.exists():
        return files
    for path in root.rglob("*"):
        if path.is_dir() and path.name in _SKIP_DIRS:
            continue
        if not path.is_file():
            continue
        if path.suffix.lower() not in _ALLOWED_EXTENSIONS:
            continue
        files.append(path)
    return files


def _scan_file(path: Path) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    suffix = path.suffix.lower()
    if suffix == ".json":
        try:
            return _scan_structured(json.loads(text))
        except Exception:
            return _scan_text(text)
    if suffix == ".jsonl":
        findings: list[dict[str, Any]] = []
        for line_no, line in enumerate(text.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                findings.extend(_scan_structured(json.loads(line), prefix=f"line[{line_no}]"))
            except Exception:
                findings.extend(_scan_text(line, prefix=f"line[{line_no}]"))
            if len(findings) >= 20:
                return findings[:20]
        return findings
    return _scan_text(text)


def _scan_text(text: str, *, prefix: str | None = None) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for name, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            snippet = match.group(0)
            if "[REDACTED" in snippet.upper():
                continue
            finding: dict[str, Any] = {
                "type": name,
                "offset": match.start(),
                "snippet": snippet[:120],
            }
            if prefix:
                finding["path"] = prefix
            findings.append(finding)
            if len(findings) >= 20:
                break
        if len(findings) >= 20:
            break
    return findings


def _scan_structured(value: Any, *, prefix: str = "") -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []

    def _walk(node: Any, path_parts: list[str]) -> None:
        nonlocal findings
        if len(findings) >= 20:
            return
        if isinstance(node, dict):
            for key, nested in node.items():
                _walk(nested, [*path_parts, str(key)])
            return
        if isinstance(node, list):
            for index, nested in enumerate(node):
                _walk(nested, [*path_parts, f"[{index}]"])
            return
        if not isinstance(node, str):
            return

        path = ".".join(part for part in path_parts if part)
        for name, pattern in _PATTERNS:
            for match in pattern.finditer(node):
                snippet = match.group(0)
                if "[REDACTED" in snippet.upper():
                    continue
                if name == "phone" and _should_skip_identifier_phone(path_parts, node):
                    continue
                findings.append(
                    {
                        "type": name,
                        "path": f"{prefix}.{path}".strip("."),
                        "offset": match.start(),
                        "snippet": snippet[:120],
                    },
                )
                if len(findings) >= 20:
                    return

    _walk(value, [])
    return findings


def _should_skip_identifier_phone(path_parts: list[str], raw_value: str) -> bool:
    last_key = ""
    for part in reversed(path_parts):
        if part and not part.startswith("["):
            last_key = part
            break
    if last_key not in _SAFE_IDENTIFIER_KEYS:
        return False
    try:
        UUID(str(raw_value or "").strip())
        return True
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Check fixtures/logs for raw PII/secrets")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument(
        "--roots",
        nargs="*",
        default=["tests/fixtures", "outputs/security"],
        help="Directories to scan",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    findings: list[dict[str, Any]] = []
    scanned_files = 0
    for root_name in args.roots:
        root = (repo_root / root_name).resolve()
        for path in _iter_files(root):
            scanned_files += 1
            file_findings = _scan_file(path)
            if not file_findings:
                continue
            findings.append(
                {
                    "file": str(path.relative_to(repo_root)),
                    "findings": file_findings,
                },
            )

    payload = {
        "pass": len(findings) == 0,
        "scanned_files": scanned_files,
        "findings": findings,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

