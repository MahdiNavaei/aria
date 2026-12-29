"""Tests for the Deterministic Replay Engine."""

from __future__ import annotations

import pytest

from aria.core.artifacts.schemas.trace import (
    ExecutionTrace,
    StepInput,
    StepOutcome,
    StepOutput,
    StepRecord,
)
from aria.core.artifacts.schemas.trace_store import TraceStore
from aria.replay.config import (
    ComparisonConfig,
    CounterfactualConfig,
    ReplayConfiguration,
    ReplayMode,
    StepFilter,
)
from aria.replay.engine import ReplayEngine
from aria.replay.mocker import MockedClock, MockedLLM, MockedRandom, MockedUI, ReplayMocker
from aria.replay.result import (
    DivergenceInfo,
    DivergenceType,
    ReplayResult,
    ReplayStatus,
    ReplayStepResult,
)


def _make_trace(step_count: int = 3, domain: str = "test") -> ExecutionTrace:
    trace = ExecutionTrace(
        task_id="task-1", goal="Test", domain=domain, session_id="s1", user_id="u1",
    )
    for i in range(step_count):
        trace.add_step(StepRecord(
            input=StepInput(capability=f"web.step{i}", parameters={"idx": i}),
            output=StepOutput(outcome=StepOutcome.SUCCESS, duration_ms=100),
        ))
    trace.complete(StepOutcome.SUCCESS)
    return trace


# ---------------------------------------------------------------------------
# Config models
# ---------------------------------------------------------------------------


def test_replay_config_defaults() -> None:
    cfg = ReplayConfiguration(trace_id="t1")
    assert cfg.mode == ReplayMode.EXACT
    assert cfg.stop_on_divergence is True


def test_step_filter() -> None:
    sf = StepFilter(start_step=1, end_step=3, skip_steps=["s2"])
    assert sf.start_step == 1


def test_counterfactual_config() -> None:
    cf = CounterfactualConfig(target_step_id="s1", modification_type="observation", new_value={"empty": True})
    assert cf.target_step_id == "s1"


# ---------------------------------------------------------------------------
# Result models
# ---------------------------------------------------------------------------


def test_replay_result_success() -> None:
    r = ReplayResult(trace_id="t1", status=ReplayStatus.SUCCESS, total_steps=5, steps_executed=5, steps_matched=5)
    assert r.success is True
    assert r.match_rate == 1.0


def test_replay_result_diverged() -> None:
    r = ReplayResult(trace_id="t1", status=ReplayStatus.DIVERGED, total_steps=5, steps_executed=3, steps_matched=2)
    assert r.success is False
    assert abs(r.match_rate - 2 / 3) < 0.01


def test_replay_result_zero_steps() -> None:
    r = ReplayResult(trace_id="t1", status=ReplayStatus.ERROR, total_steps=0, steps_executed=0)
    assert r.match_rate == 0.0


def test_replay_result_to_summary() -> None:
    r = ReplayResult(trace_id="t1", status=ReplayStatus.SUCCESS, total_steps=3, steps_executed=3, steps_matched=3)
    s = r.to_summary()
    assert s["status"] == "success"
    assert "100.0%" in s["match_rate"]


def test_divergence_info_display() -> None:
    d = DivergenceInfo(step_id="s1", step_index=0, divergence_type=DivergenceType.ACTION, message="mismatch")
    assert "step 0" in d.to_display()


# ---------------------------------------------------------------------------
# Mocker
# ---------------------------------------------------------------------------


def test_mocked_ui() -> None:
    trace = _make_trace(2)
    ui = MockedUI(trace)
    # Steps in _make_trace have no observation so all return None
    assert ui.get_observation("nonexistent") is None


def test_mocked_clock() -> None:
    trace = _make_trace(2)
    clock = MockedClock(trace)
    t1 = clock.now()
    clock.advance()
    t2 = clock.now()
    assert t1 is not None
    assert t2 is not None


def test_mocked_random() -> None:
    rng = MockedRandom(seed=42)
    v1 = rng.random()
    v2 = rng.random()
    assert 0.0 <= v1 <= 1.0
    assert v1 != v2  # extremely unlikely with different calls


@pytest.mark.asyncio
async def test_mocker_context_manager() -> None:
    trace = _make_trace(1)
    mocker = ReplayMocker(trace)
    async with mocker.mock_all() as m:
        assert m is mocker
    # No error after exit


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_engine_replay_not_found() -> None:
    engine = ReplayEngine(trace_store=TraceStore(base_path="__nonexistent__"))
    result = await engine.replay("missing-trace")
    assert result.status == ReplayStatus.ERROR
    assert "not found" in (result.message or "").lower()


@pytest.mark.asyncio
async def test_engine_replay_success(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace(3)
    store.save(trace)

    engine = ReplayEngine(trace_store=store)
    result = await engine.replay(trace.trace_id)
    assert result.status == ReplayStatus.SUCCESS
    assert result.steps_executed == 3
    assert result.steps_matched == 3
    assert result.match_rate == 1.0


@pytest.mark.asyncio
async def test_replay_actual_is_reexecuted_not_copied_from_expected(tmp_path) -> None:
    """Release-blocker: a replay decision change must be observable."""
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace(2)
    store.save(trace)

    def changed_decision(step, _mocker):
        return {"capability": "web.changed", "parameters": {"idx": step.step_index}}

    result = await ReplayEngine(
        trace_store=store,
        step_reexecutor=changed_decision,
    ).replay(trace.trace_id)
    assert result.status == ReplayStatus.DIVERGED
    assert result.first_divergence is not None
    assert result.first_divergence.step_index == 0
    assert result.first_divergence.actual["capability"] == "web.changed"


@pytest.mark.asyncio
async def test_engine_replay_with_filter(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace(5)
    store.save(trace)

    config = ReplayConfiguration(
        trace_id=trace.trace_id,
        step_filter=StepFilter(start_step=2, end_step=2),  # slice [2:][:2] = 2 steps
    )
    engine = ReplayEngine(trace_store=store)
    result = await engine.replay_with_config(config)
    assert result.steps_executed == 2


@pytest.mark.asyncio
async def test_engine_counterfactual(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace(3)
    step_id = trace.steps[1].step_id
    store.save(trace)

    config = ReplayConfiguration(
        trace_id=trace.trace_id,
        mode=ReplayMode.COUNTERFACTUAL,
        counterfactuals=[CounterfactualConfig(
            target_step_id=step_id,
            modification_type="observation",
            new_value={"empty_page": True},
            label="no_elements",
        )],
    )
    engine = ReplayEngine(trace_store=store)
    result = await engine.replay_with_config(config)
    assert len(result.counterfactual_results) == 1
    cf = result.counterfactual_results[0]
    assert cf.label == "no_elements"
    assert cf.final_outcome_changed is True


@pytest.mark.asyncio
async def test_engine_counterfactual_missing_step(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = _make_trace(2)
    store.save(trace)

    config = ReplayConfiguration(
        trace_id=trace.trace_id,
        mode=ReplayMode.COUNTERFACTUAL,
        counterfactuals=[CounterfactualConfig(target_step_id="nonexistent", modification_type="x")],
    )
    engine = ReplayEngine(trace_store=store)
    result = await engine.replay_with_config(config)
    assert result.counterfactual_results[0].analysis == "Target step not found"
