from __future__ import annotations

from pathlib import Path

import yaml

from aria.adapters.kafka import topics as kafka_topics
from aria.core.teacher_judge.kafka_contracts import KafkaTopicMap


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def test_phase3_retry_topics_exist_in_runtime_and_contracts() -> None:
    assert kafka_topics.RETRY_T1_TOPIC == KafkaTopicMap.RETRY_T1
    assert kafka_topics.RETRY_T2_TOPIC == KafkaTopicMap.RETRY_T2
    assert kafka_topics.RETRY_T3_TOPIC == KafkaTopicMap.RETRY_T3

    repo_root = Path(__file__).resolve().parents[3]
    topics_doc = _load_yaml(repo_root / "contracts" / "kafka" / "topics.yml")
    topic_names = {str(item["topic_name"]) for item in topics_doc.get("topics", [])}
    assert {KafkaTopicMap.RETRY_T1, KafkaTopicMap.RETRY_T2, KafkaTopicMap.RETRY_T3}.issubset(topic_names)

    policy_doc = _load_yaml(repo_root / "contracts" / "kafka" / "compatibility_policy.yml")
    policy_topics = {str(item["topic"]) for item in policy_doc.get("topics", [])}
    assert {KafkaTopicMap.RETRY_T1, KafkaTopicMap.RETRY_T2, KafkaTopicMap.RETRY_T3}.issubset(policy_topics)

    for topic in (KafkaTopicMap.RETRY_T1, KafkaTopicMap.RETRY_T2, KafkaTopicMap.RETRY_T3):
        schema_path = repo_root / "contracts" / "kafka" / "schemas" / topic / "v1" / "schema.json"
        assert schema_path.exists()

