from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/event_envelope/v1/event_envelope.schema.json",
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object"}',
    )
    _write(
        repo / "contracts/kafka/topics.yml",
        """
topics:
  - topic_name: test.topic.v1
    purpose: test
    producers: [src/aria/adapters/kafka/topics.py]
    consumers: [src/aria/adapters/kafka/consumer.py]
    schema_subject: test.topic.v1-value
    retention_expectation: 7d
    sla: P1
""".strip(),
    )
    _write(
        repo / "contracts/kafka/compatibility_policy.yml",
        """
default_compatibility: BACKWARD
sensitive_default_compatibility: BACKWARD_TRANSITIVE
topics:
  - topic: test.topic.v1
    subject: test.topic.v1-value
    compatibility_mode: BACKWARD
    sensitive: false
    owner_domain: core
""".strip(),
    )
    _write(
        repo / "contracts/kafka/schemas/test.topic.v1/v1/schema.json",
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object"}',
    )
    _write(repo / "src/aria/adapters/kafka/topics.py", 'TEST_TOPIC = "test.topic.v1"\n')
    _write(repo / "src/aria/core/teacher_judge/kafka_contracts.py", "class KafkaTopicMap:\n    pass\n")
    return repo


def _git_init(repo: Path) -> None:
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.email", "tests@example.com"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "config", "user.name", "Test Runner"], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "commit", "-m", "baseline"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )


def test_schema_check_passes_for_valid_minimal_repo(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    script = Path(__file__).resolve().parents[3] / "scripts/schema_check.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True


def test_schema_check_fails_on_missing_topic_ownership(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    _write(
        repo / "src/aria/adapters/kafka/topics.py",
        'TEST_TOPIC = "test.topic.v1"\nMISSING_TOPIC = "missing.topic.v1"\n',
    )
    script = Path(__file__).resolve().parents[3] / "scripts/schema_check.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["pass"] is False
    assert any("missing.topic.v1" in err for err in payload["errors"])


def test_schema_check_fails_schema_change_without_upgrade_note(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    _git_init(repo)
    _write(
        repo / "contracts/kafka/schemas/test.topic.v1/v2/schema.json",
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","properties":{"x":{"type":"string"}}}',
    )
    script = Path(__file__).resolve().parents[3] / "scripts/schema_check.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert payload["pass"] is False
    assert any("schema changes detected" in err for err in payload["errors"])


def test_schema_check_passes_schema_change_with_upgrade_note(tmp_path: Path) -> None:
    repo = _make_repo(tmp_path)
    _git_init(repo)
    _write(
        repo / "contracts/kafka/schemas/test.topic.v1/v2/schema.json",
        '{"$schema":"https://json-schema.org/draft/2020-12/schema","type":"object","properties":{"x":{"type":"string"}}}',
    )
    _write(
        repo / "docs/schema-changes/2026-02-21.md",
        """
# Schema Change Note

## Consumer Rollout
- consumer-first: upgrade consumers before producers.

## Producer Rollout
- Deploy producers after all consumers can parse v2.

## Verification
- Validate compatibility and real consume flow.
""".strip(),
    )
    script = Path(__file__).resolve().parents[3] / "scripts/schema_check.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
