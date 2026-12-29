#!/usr/bin/env python3
"""Ensure every code-level Kafka topic is declared in ownership map."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml


TOPIC_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]+$")


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _extract_topics(paths: list[Path]) -> set[str]:
    results: set[str] = set()
    value_pattern = re.compile(r'["\']([a-z][a-z0-9_.-]+)["\']')
    for path in paths:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#"):
                continue
            for value in value_pattern.findall(line):
                if TOPIC_PATTERN.match(value) and (value.startswith("aria.") or value.endswith(".v1")):
                    results.add(value)
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Kafka topic ownership declarations")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    topics_file = repo_root / "contracts/kafka/topics.yml"
    if not topics_file.exists():
        print(json.dumps({"pass": False, "error": "missing contracts/kafka/topics.yml"}, indent=2))
        return 1

    declared_yaml = _load_yaml(topics_file)
    declared_topics = {
        str(row.get("topic_name"))
        for row in declared_yaml.get("topics", [])
        if isinstance(row, dict) and row.get("topic_name")
    }

    code_topics = _extract_topics(
        [
            repo_root / "src/aria/adapters/kafka/topics.py",
            repo_root / "src/aria/core/teacher_judge/kafka_contracts.py",
        ],
    )

    missing = sorted(code_topics - declared_topics)
    undeclared_metadata: list[str] = []
    for row in declared_yaml.get("topics", []):
        if not isinstance(row, dict):
            continue
        for key in ("topic_name", "producers", "consumers", "schema_subject", "sla"):
            if key not in row:
                undeclared_metadata.append(f"{row.get('topic_name')}:missing_{key}")

    payload = {
        "pass": not missing and not undeclared_metadata,
        "code_topics_count": len(code_topics),
        "declared_topics_count": len(declared_topics),
        "missing_topics": missing,
        "metadata_issues": undeclared_metadata,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if payload["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
