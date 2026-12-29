from __future__ import annotations

from pathlib import Path


def test_brain_executor_has_no_param_based_timeout_or_retry_reads() -> None:
    source = Path("src/aria/core/brain/nodes/executor.py").read_text(encoding="utf-8")
    forbidden_patterns = [
        'step.parameters.get("timeout"',
        "step.parameters.get('timeout'",
        'step.parameters.get("retry_count"',
        "step.parameters.get('retry_count'",
        'step.parameters.get("retry"',
        "step.parameters.get('retry'",
        'step.parameters.get("backoff"',
        "step.parameters.get('backoff'",
    ]
    for pattern in forbidden_patterns:
        assert pattern not in source, f"Forbidden config read found in executor: {pattern}"
