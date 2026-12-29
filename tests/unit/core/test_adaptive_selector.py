from __future__ import annotations

from pathlib import Path

from aria.core.llm.adaptive_selector import AdaptiveModelSelector
from aria.core.llm.router import Language, TaskType


def test_selector_prefers_better_quality_with_same_latency(tmp_path: Path) -> None:
    selector = AdaptiveModelSelector(
        enabled=True,
        state_path=str(tmp_path / "adaptive-state.json"),
        min_samples=1,
        exploration_rate=0.0,
        latency_budget_ms={"default": 5000},
    )
    for _ in range(6):
        selector.observe(
            model="model-a",
            task_type=TaskType.GENERAL,
            language=Language.EN,
            success=False,
            quality=0.2,
            latency_ms=1200,
        )
        selector.observe(
            model="model-b",
            task_type=TaskType.GENERAL,
            language=Language.EN,
            success=True,
            quality=0.9,
            latency_ms=1200,
        )

    selected = selector.select(
        candidates=["model-a", "model-b"],
        task_type=TaskType.GENERAL,
        language=Language.EN,
    )
    assert selected == "model-b"


def test_selector_persists_state(tmp_path: Path) -> None:
    state_path = tmp_path / "adaptive-state.json"
    selector = AdaptiveModelSelector(
        enabled=True,
        state_path=str(state_path),
        min_samples=1,
        exploration_rate=0.0,
    )
    selector.observe(
        model="model-x",
        task_type=TaskType.CODING,
        language=Language.EN,
        success=True,
        quality=1.0,
        latency_ms=800,
    )

    selector_reloaded = AdaptiveModelSelector(
        enabled=True,
        state_path=str(state_path),
        min_samples=1,
        exploration_rate=0.0,
    )
    selected = selector_reloaded.select(
        candidates=["model-x"],
        task_type=TaskType.CODING,
        language=Language.EN,
    )
    assert selected == "model-x"
