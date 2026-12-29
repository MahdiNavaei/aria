#!/usr/bin/env python3
"""Validate Kafka/Event envelope schemas and governance metadata."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any

import yaml


TOPIC_PATTERN = re.compile(r"^[a-z][a-z0-9_.-]+$")
COMPATIBILITY_MODES = {"BACKWARD", "BACKWARD_TRANSITIVE", "FULL", "FULL_TRANSITIVE"}


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _extract_topics_from_code(repo_root: Path) -> set[str]:
    topics: set[str] = set()
    targets = [
        repo_root / "src/aria/adapters/kafka/topics.py",
        repo_root / "src/aria/core/teacher_judge/kafka_contracts.py",
    ]
    value_pattern = re.compile(r'["\']([a-z][a-z0-9_.-]+)["\']')
    for target in targets:
        if not target.exists():
            continue
        for line in target.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("#"):
                continue
            for match in value_pattern.findall(line):
                if TOPIC_PATTERN.match(match) and (match.startswith("aria.") or match.endswith(".v1")):
                    topics.add(match)
    return topics


def _schema_files(repo_root: Path) -> list[Path]:
    roots = [
        repo_root / "contracts/event_envelope",
        repo_root / "contracts/kafka/schemas",
    ]
    files: list[Path] = []
    for root in roots:
        if root.exists():
            files.extend(sorted(root.rglob("schema.json")))
    return files


def _validate_schema_files(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for schema_file in _schema_files(repo_root):
        try:
            data = json.loads(schema_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{schema_file}: invalid JSON ({exc})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{schema_file}: schema root must be object")
            continue
        if "$schema" not in data:
            errors.append(f"{schema_file}: missing $schema")
    return errors


def _validate_topics_and_policy(repo_root: Path) -> list[str]:
    errors: list[str] = []
    topics_path = repo_root / "contracts/kafka/topics.yml"
    policy_path = repo_root / "contracts/kafka/compatibility_policy.yml"
    schemas_root = repo_root / "contracts/kafka/schemas"
    if not topics_path.exists():
        return ["contracts/kafka/topics.yml not found"]
    if not policy_path.exists():
        return ["contracts/kafka/compatibility_policy.yml not found"]

    topics_yaml = _load_yaml(topics_path)
    policy_yaml = _load_yaml(policy_path)
    topic_rows = topics_yaml.get("topics", [])
    policy_rows = policy_yaml.get("topics", [])

    declared_topics = {str(row.get("topic_name")) for row in topic_rows if isinstance(row, dict)}
    policy_topics = {str(row.get("topic")) for row in policy_rows if isinstance(row, dict)}

    for row in topic_rows:
        if not isinstance(row, dict):
            errors.append("contracts/kafka/topics.yml contains non-object topic row")
            continue
        required = {"topic_name", "purpose", "producers", "consumers", "schema_subject", "retention_expectation", "sla"}
        missing = sorted(required - set(row.keys()))
        if missing:
            errors.append(f"topics.yml row missing fields {missing}: {row}")

    for row in policy_rows:
        if not isinstance(row, dict):
            errors.append("compatibility_policy.yml contains non-object topic row")
            continue
        mode = str(row.get("compatibility_mode") or "")
        if mode not in COMPATIBILITY_MODES:
            errors.append(f"compatibility_policy.yml invalid mode '{mode}' for topic {row.get('topic')}")

    code_topics = _extract_topics_from_code(repo_root)
    missing_ownership = sorted(code_topics - declared_topics)
    missing_policy = sorted(code_topics - policy_topics)
    if missing_ownership:
        errors.append(f"topics present in code but missing in topics.yml: {missing_ownership}")
    if missing_policy:
        errors.append(f"topics present in code but missing in compatibility_policy.yml: {missing_policy}")

    for topic in declared_topics:
        topic_dir = schemas_root / topic
        if not topic_dir.exists():
            errors.append(f"missing schema directory for topic '{topic}': {topic_dir}")
            continue
        version_dirs = sorted([p.name for p in topic_dir.iterdir() if p.is_dir() and p.name.startswith("v")])
        if not version_dirs:
            errors.append(f"topic '{topic}' has no version folders under {topic_dir}")
            continue
        for version in version_dirs:
            schema_file = topic_dir / version / "schema.json"
            if not schema_file.exists():
                errors.append(f"missing schema.json for topic '{topic}' version '{version}'")
    return errors


def _validate_schema_version_bumps(repo_root: Path) -> list[str]:
    errors: list[str] = []
    diff_rows = _schema_diff_rows(repo_root)
    if not diff_rows:
        return errors

    modified_by_topic: dict[str, set[str]] = {}
    added_by_topic: dict[str, set[str]] = {}
    pattern = re.compile(r"contracts/kafka/schemas/([^/]+)/([^/]+)/schema\.json$")
    for status, path in diff_rows:
        path = path.replace("\\", "/")
        match = pattern.search(path.replace("\\", "/"))
        if not match:
            continue
        topic, version = match.group(1), match.group(2)
        if status.startswith("M"):
            modified_by_topic.setdefault(topic, set()).add(version)
        if status.startswith("A"):
            added_by_topic.setdefault(topic, set()).add(version)

    for topic, modified_versions in sorted(modified_by_topic.items()):
        if not added_by_topic.get(topic):
            errors.append(
                f"schema modified without version bump for topic '{topic}': modified={sorted(modified_versions)}",
            )
    return errors


def _git_diff_rows(repo_root: Path, *paths: str) -> list[tuple[str, str]]:
    probe = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", "--is-inside-work-tree"],
        capture_output=True,
        text=True,
        check=False,
    )
    if probe.returncode != 0:
        return []

    cmd = ["git", "-C", str(repo_root), "diff", "--name-status", "--"]
    cmd.extend(paths)
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode not in (0, 1):
        return []
    rows: list[tuple[str, str]] = []
    for raw_line in proc.stdout.splitlines():
        parts = raw_line.split("\t")
        if len(parts) < 2:
            continue
        rows.append((parts[0].strip(), parts[-1].strip()))

    status_cmd = ["git", "-C", str(repo_root), "status", "--porcelain", "--untracked-files=all", "--"]
    status_cmd.extend(paths)
    status_proc = subprocess.run(status_cmd, capture_output=True, text=True, check=False)
    if status_proc.returncode in (0, 1):
        for raw_line in status_proc.stdout.splitlines():
            line = raw_line.rstrip()
            if not line:
                continue
            status = line[:2]
            rel_path = line[3:].strip() if len(line) > 3 else ""
            if not rel_path:
                continue
            if status == "??":
                rows.append(("A", rel_path))
            elif "M" in status:
                rows.append(("M", rel_path))
            elif "A" in status:
                rows.append(("A", rel_path))

    dedup: dict[tuple[str, str], tuple[str, str]] = {}
    for status, rel_path in rows:
        dedup[(status, rel_path)] = (status, rel_path)
    return sorted(dedup.values(), key=lambda item: item[1])


def _schema_diff_rows(repo_root: Path) -> list[tuple[str, str]]:
    return _git_diff_rows(
        repo_root,
        "contracts/kafka/schemas",
        "contracts/event_envelope",
    )


def _validate_schema_upgrade_order_notes(repo_root: Path) -> list[str]:
    errors: list[str] = []
    schema_changes = _schema_diff_rows(repo_root)
    if not schema_changes:
        return errors

    changed_schema_paths = [
        path.replace("\\", "/")
        for _, path in schema_changes
        if path.replace("\\", "/").startswith(("contracts/kafka/schemas/", "contracts/event_envelope/"))
    ]
    if not changed_schema_paths:
        return errors

    note_rows = _git_diff_rows(repo_root, "docs/schema-changes", "Docs/schema-changes")
    note_paths = [
        path.replace("\\", "/")
        for _, path in note_rows
        if path.replace("\\", "/").startswith(("docs/schema-changes/", "Docs/schema-changes/"))
        and path.lower().endswith(".md")
        and not path.lower().endswith("template.md")
    ]
    if not note_paths:
        errors.append(
            "schema changes detected but no docs/schema-changes/<YYYY-MM-DD>.md upgrade note was added/updated",
        )
        return errors

    required_markers = (
        "## Consumer Rollout",
        "## Producer Rollout",
        "## Verification",
    )
    consumer_first_pattern = re.compile(
        r"(consumer[- ]first|upgrade\s+consumers?\s+before\s+producers?)",
        re.IGNORECASE,
    )

    valid_note_found = False
    for rel_path in note_paths:
        note_file = repo_root / Path(rel_path)
        if not note_file.exists():
            continue
        content = note_file.read_text(encoding="utf-8")
        if not all(marker in content for marker in required_markers):
            continue
        if not consumer_first_pattern.search(content):
            continue
        valid_note_found = True
        break

    if not valid_note_found:
        errors.append(
            "schema change note must include Consumer Rollout/Producer Rollout/Verification sections and consumer-first upgrade plan",
        )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Kafka/Event envelope schema governance artifacts")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    errors.extend(_validate_schema_files(repo_root))
    errors.extend(_validate_topics_and_policy(repo_root))
    errors.extend(_validate_schema_version_bumps(repo_root))
    errors.extend(_validate_schema_upgrade_order_notes(repo_root))

    result = {
        "repo_root": str(repo_root),
        "errors": errors,
        "pass": not errors,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
