# Kafka Contracts

This directory contains:

- `schemas/`: topic-level JSON Schemas by version.
- `compatibility_policy.yml`: compatibility mode per subject/topic.
- `topics.yml`: ownership, producer/consumer mapping, retention and SLA.

Validation scripts:

- `scripts/schema_check.py`
- `scripts/schema_register_dry_run.py`
- `scripts/ci/check_topic_ownership.py`

