#!/usr/bin/env python3
"""Validate the project's configured Conventional Commit types and scopes."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import yaml

HEADER = re.compile(
    r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9_-]+)\))?"
    r"(?P<breaking>!)?: (?P<subject>\S.*)$",
)


def _configured_values(config: dict[str, Any], rule_name: str) -> set[str]:
    """Read the allowed values from the repository's commitlint configuration."""
    rule = config.get("rules", {}).get(rule_name)
    if not isinstance(rule, list) or len(rule) < 3 or not isinstance(rule[2], list):
        raise ValueError(f"Invalid {rule_name} rule in .commitlintrc.yaml")
    return {str(value) for value in rule[2]}


def validate_message(message: str, config: dict[str, Any]) -> list[str]:
    """Return Conventional Commit violations for a single commit message."""
    header = next(
        (
            line.strip()
            for line in message.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ),
        "",
    )
    match = HEADER.fullmatch(header)
    if match is None:
        return ["header must use type(scope): subject Conventional Commit syntax"]

    errors: list[str] = []
    if match.group("type") not in _configured_values(config, "type-enum"):
        errors.append(f"unsupported commit type: {match.group('type')}")

    scope = match.group("scope")
    if scope is not None and scope not in _configured_values(config, "scope-enum"):
        errors.append(f"unsupported commit scope: {scope}")

    subject = match.group("subject")
    if len(header) > 72:
        errors.append("commit header must not exceed 72 characters")
    if subject[0].isupper():
        errors.append("commit subject must not use sentence case")
    if subject.endswith("."):
        errors.append("commit subject must not end with a period")

    lines = message.splitlines()
    header_index = next(
        (
            index
            for index, line in enumerate(lines)
            if line.strip() and not line.lstrip().startswith("#")
        ),
        0,
    )
    body_lines = lines[header_index + 1 :]
    if any(line.strip() and not line.lstrip().startswith("#") for line in body_lines):
        if body_lines and body_lines[0].strip():
            errors.append("commit body must be separated from the header by a blank line")
    return errors


def main() -> int:
    """Validate commit message files passed by pre-commit."""
    config_path = Path(".commitlintrc.yaml")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(config, dict):
        raise ValueError(".commitlintrc.yaml must contain a mapping")

    files = [Path(filename) for filename in sys.argv[1:]]
    if not files:
        return 0

    failed = False
    for path in files:
        errors = validate_message(path.read_text(encoding="utf-8"), config)
        if errors:
            failed = True
            for error in errors:
                print(f"{path}: {error}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
