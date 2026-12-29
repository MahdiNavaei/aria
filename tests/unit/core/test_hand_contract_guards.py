from __future__ import annotations

from pathlib import Path


def test_no_execution_context_redefined_in_hand_layer() -> None:
    hand_root = Path("src/aria/core/hand")
    for path in hand_root.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert "class ExecutionContext" not in source, f"ExecutionContext redefined in {path}"


def test_hand_executor_does_not_read_runtime_timeout_or_retry_from_parameters() -> None:
    source = Path("src/aria/core/hand/executor.py").read_text(encoding="utf-8")
    forbidden_patterns = [
        'parameters.get("timeout"',
        "parameters.get('timeout'",
        'parameters.get("retry_count"',
        "parameters.get('retry_count'",
        'parameters.get("retry"',
        "parameters.get('retry'",
        'parameters.get("backoff"',
        "parameters.get('backoff'",
    ]
    for pattern in forbidden_patterns:
        assert pattern not in source, f"Forbidden runtime config read found: {pattern}"


def test_hand_execute_with_retry_has_no_hidden_loop() -> None:
    source = Path("src/aria/core/hand/hand.py").read_text(encoding="utf-8")
    assert "def execute_with_retry" in source
    assert "for attempt in range" not in source
    assert "retries are owned by HandExecutor" in source


def test_no_llm_or_model_generation_calls_in_hand_or_adapters_execution_boundary() -> None:
    roots = [Path("src/aria/core/hand"), Path("src/aria/adapters")]
    forbidden_patterns = [
        "from aria.core.llm import",
        "import aria.core.llm",
        "get_llm_client(",
        "ChatOllama(",
        ".generate(",
    ]
    violations: list[str] = []
    for root in roots:
        for path in root.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            for pattern in forbidden_patterns:
                if pattern in source:
                    violations.append(f"{path}: {pattern}")
    assert violations == [], "Forbidden LLM/model usage found:\n" + "\n".join(violations)


def test_agentic_browser_loop_not_reachable_from_hand_execution_path() -> None:
    source = Path("src/aria/adapters/browser/adapter.py").read_text(encoding="utf-8")
    assert "fallback = await self.execute_natural_language(" not in source
    assert "if capability == Capability.WEB_AGENT:" in source
    assert "return await self._agent(parameters, context)" in source


def test_retry_owner_static_guard_for_hand_and_adapter_paths() -> None:
    roots = [
        Path("src/aria/core/hand"),
        Path("src/aria/adapters/browser"),
        Path("src/aria/adapters/desktop"),
        Path("src/aria/adapters/cursor"),
        Path("src/aria/adapters/ml"),
    ]
    allow_attempt_loop = {
        Path("src/aria/core/hand/executor.py").as_posix(),
        Path("src/aria/core/hand/idempotency_store.py").as_posix(),
    }
    violations: list[str] = []
    for root in roots:
        for path in root.rglob("*.py"):
            normalized = path.as_posix()
            source = path.read_text(encoding="utf-8")
            if normalized in allow_attempt_loop:
                continue
            for token in (
                "while attempt <",
                "while attempts <",
                "for attempt in range",
                "for attempts in range",
            ):
                if token in source:
                    violations.append(f"{path}: {token}")
    assert violations == [], "Unexpected retry loops outside retry-owner modules:\n" + "\n".join(violations)
