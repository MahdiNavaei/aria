"""Tests for the execution trace schema."""

from __future__ import annotations

import pytest

from aria.core.artifacts.schemas.trace import (
    ExecutionTrace,
    ObservationSnapshot,
    ReplayConfiguration,
    StepInput,
    StepOutcome,
    StepOutput,
    StepRecord,
)
from aria.core.artifacts.schemas.trace_store import TraceStore


def _make_step(capability: str, outcome: StepOutcome = StepOutcome.SUCCESS) -> StepRecord:
    return StepRecord(
        input=StepInput(capability=capability, parameters={"key": "val"}),
        output=StepOutput(outcome=outcome, duration_ms=100),
    )


# ---------------------------------------------------------------------------
# ExecutionTrace
# ---------------------------------------------------------------------------


def test_execution_trace_add_step() -> None:
    trace = ExecutionTrace(
        task_id="t1", goal="Apply", domain="job_apply", session_id="s1", user_id="u1",
    )
    trace.add_step(_make_step("web.click"))
    trace.add_step(_make_step("web.fill"))
    assert trace.step_count == 2
    assert trace.success_count == 2
    assert trace.steps[0].step_index == 0
    assert trace.steps[1].step_index == 1


def test_execution_trace_failure_count() -> None:
    trace = ExecutionTrace(
        task_id="t2", goal="G", domain="d", session_id="s", user_id="u",
    )
    trace.add_step(_make_step("web.click", StepOutcome.SUCCESS))
    trace.add_step(_make_step("web.fill", StepOutcome.FAILED))
    assert trace.success_count == 1
    assert trace.failure_count == 1


def test_execution_trace_complete_sets_hash() -> None:
    trace = ExecutionTrace(
        task_id="t3", goal="G", domain="d", session_id="s", user_id="u",
    )
    trace.add_step(_make_step("web.click"))
    trace.complete(StepOutcome.SUCCESS)
    assert trace.content_hash is not None
    assert len(trace.content_hash) == 64  # SHA-256 hex


def test_execution_trace_complete_records_duration() -> None:
    trace = ExecutionTrace(
        task_id="t4", goal="G", domain="d", session_id="s", user_id="u",
    )
    trace.complete(StepOutcome.SUCCESS)
    assert trace.total_duration_ms is not None
    assert trace.total_duration_ms >= 0


def test_get_failed_steps() -> None:
    trace = ExecutionTrace(
        task_id="t5", goal="G", domain="d", session_id="s", user_id="u",
    )
    trace.add_step(_make_step("web.click", StepOutcome.SUCCESS))
    trace.add_step(_make_step("web.fill", StepOutcome.FAILED))
    trace.add_step(_make_step("web.submit", StepOutcome.FAILED))
    failed = trace.get_failed_steps()
    assert len(failed) == 2


def test_get_step_by_capability() -> None:
    trace = ExecutionTrace(
        task_id="t6", goal="G", domain="d", session_id="s", user_id="u",
    )
    trace.add_step(_make_step("web.click"))
    trace.add_step(_make_step("web.fill"))
    trace.add_step(_make_step("web.click"))
    assert len(trace.get_step_by_capability("web.click")) == 2


def test_human_intervention_count() -> None:
    trace = ExecutionTrace(
        task_id="t7", goal="G", domain="d", session_id="s", user_id="u",
    )
    step = _make_step("web.click")
    step.was_human_involved = True
    trace.add_step(step)
    assert trace.human_intervention_count == 1


# ---------------------------------------------------------------------------
# ReplayConfiguration
# ---------------------------------------------------------------------------


def test_replay_config_defaults() -> None:
    cfg = ReplayConfiguration()
    assert cfg.mode == "exact"
    assert cfg.speed_multiplier == 1.0
    assert cfg.enable_learning is False


# ---------------------------------------------------------------------------
# TraceStore
# ---------------------------------------------------------------------------


def test_trace_store_save_and_load(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    trace = ExecutionTrace(
        task_id="t8", goal="G", domain="job_apply", session_id="s", user_id="u",
    )
    trace.add_step(_make_step("web.click"))
    trace.complete(StepOutcome.SUCCESS)
    path = store.save(trace)
    assert path

    loaded = store.load(trace.trace_id)
    assert loaded is not None
    assert loaded.trace_id == trace.trace_id
    assert loaded.step_count == 1
    assert loaded.content_hash == trace.content_hash


def test_trace_store_load_missing(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    assert store.load("nonexistent") is None


def test_trace_store_get_recent(tmp_path) -> None:
    store = TraceStore(base_path=str(tmp_path / "traces"))
    for i in range(3):
        trace = ExecutionTrace(
            task_id=f"t{i}", goal="G", domain="test", session_id="s", user_id="u",
        )
        trace.complete(StepOutcome.SUCCESS)
        store.save(trace)
    recent = store.get_recent(domain="test", limit=10)
    assert len(recent) == 3
