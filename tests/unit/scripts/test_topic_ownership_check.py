from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_topic_ownership_check_detects_missing_topic(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/kafka/topics.yml",
        """
topics:
  - topic_name: only.topic.v1
    purpose: test
    producers: []
    consumers: []
    schema_subject: only.topic.v1-value
    retention_expectation: 7d
    sla: P1
""".strip(),
    )
    _write(repo / "src/aria/adapters/kafka/topics.py", 'TOPIC_A = "only.topic.v1"\nTOPIC_B = "missing.topic.v1"\n')
    _write(repo / "src/aria/core/teacher_judge/kafka_contracts.py", "class KafkaTopicMap:\n    pass\n")

    script = Path(__file__).resolve().parents[3] / "scripts/ci/check_topic_ownership.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 1
    payload = json.loads(proc.stdout)
    assert "missing.topic.v1" in payload["missing_topics"]


def test_topic_ownership_check_passes_when_declared(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    _write(
        repo / "contracts/kafka/topics.yml",
        """
topics:
  - topic_name: only.topic.v1
    purpose: test
    producers: []
    consumers: []
    schema_subject: only.topic.v1-value
    retention_expectation: 7d
    sla: P1
""".strip(),
    )
    _write(repo / "src/aria/adapters/kafka/topics.py", 'TOPIC_A = "only.topic.v1"\n')
    _write(repo / "src/aria/core/teacher_judge/kafka_contracts.py", "class KafkaTopicMap:\n    pass\n")

    script = Path(__file__).resolve().parents[3] / "scripts/ci/check_topic_ownership.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--repo-root", str(repo)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    payload = json.loads(proc.stdout)
    assert payload["pass"] is True
