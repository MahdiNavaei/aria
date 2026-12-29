"""Tests for the Trust Envelope."""

from __future__ import annotations

import pytest

from aria.core.trust.envelope import TrustEnvelope, TrustLevel, TrustState


# ---------------------------------------------------------------------------
# TrustState
# ---------------------------------------------------------------------------


def test_trust_state_defaults() -> None:
    state = TrustState()
    assert state.level == TrustLevel.MEDIUM
    assert state.composite_score == 0.5


def test_trust_state_record_level_change() -> None:
    state = TrustState()
    state.record_level_change(TrustLevel.HIGH)
    assert state.level == TrustLevel.HIGH
    assert len(state.level_history) == 1
    assert state.level_history[0]["new_level"] == "high"


def test_trust_state_no_change_same_level() -> None:
    state = TrustState()
    state.record_level_change(TrustLevel.MEDIUM)  # same as default
    assert len(state.level_history) == 0


# ---------------------------------------------------------------------------
# TrustEnvelope
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_envelope_default_level() -> None:
    env = TrustEnvelope()
    assert env.level == TrustLevel.MEDIUM


@pytest.mark.asyncio
async def test_envelope_evaluate_default() -> None:
    env = TrustEnvelope()
    level = await env.evaluate()
    # Default signals are all 0.5 -> composite 0.5 -> MEDIUM
    assert level == TrustLevel.MEDIUM


@pytest.mark.asyncio
async def test_envelope_high_signals() -> None:
    env = TrustEnvelope()

    async def high_signals() -> dict[str, float]:
        return {"environment": 0.9, "skill": 0.9, "execution": 0.9}

    env.register_signal_collector(high_signals)
    level = await env.evaluate()
    assert level == TrustLevel.HIGH


@pytest.mark.asyncio
async def test_envelope_low_signals() -> None:
    env = TrustEnvelope()

    async def low_signals() -> dict[str, float]:
        return {"environment": 0.1, "skill": 0.1, "execution": 0.1}

    env.register_signal_collector(low_signals)
    level = await env.evaluate()
    assert level == TrustLevel.LOW


@pytest.mark.asyncio
async def test_record_success_boosts() -> None:
    env = TrustEnvelope()
    initial = env.state.execution_confidence
    await env.record_success()
    assert env.state.execution_confidence > initial
    assert env.state.consecutive_successes == 1
    assert env.state.consecutive_failures == 0


@pytest.mark.asyncio
async def test_record_failure_penalises() -> None:
    env = TrustEnvelope()
    initial = env.state.execution_confidence
    await env.record_failure("high")
    assert env.state.execution_confidence < initial
    assert env.state.consecutive_failures == 1


@pytest.mark.asyncio
async def test_consecutive_failures_hit_skill() -> None:
    env = TrustEnvelope()
    env._state.skill_confidence = 0.8
    for _ in range(3):
        await env.record_failure("medium")
    assert env.state.skill_confidence < 0.8


@pytest.mark.asyncio
async def test_enter_domain() -> None:
    env = TrustEnvelope()
    await env.enter_domain("job_apply", familiarity=0.9)
    assert env.state.current_domain == "job_apply"
    assert env.state.environment_confidence == 0.9


@pytest.mark.asyncio
async def test_level_change_callback() -> None:
    env = TrustEnvelope()
    recorded: list[TrustLevel] = []

    async def cb(level: TrustLevel) -> None:
        recorded.append(level)

    env.on_level_change(cb)

    async def high_signals() -> dict[str, float]:
        return {"environment": 0.95, "skill": 0.95, "execution": 0.95}

    env.register_signal_collector(high_signals)
    await env.evaluate()
    assert TrustLevel.HIGH in recorded


@pytest.mark.asyncio
async def test_get_constraints() -> None:
    env = TrustEnvelope()
    constraints = env.get_constraints()
    assert constraints.trust_level == TrustLevel.MEDIUM


@pytest.mark.asyncio
async def test_should_ask_human() -> None:
    env = TrustEnvelope()
    # MEDIUM trust requires human for irreversible
    assert env.should_ask_human("job.apply") is True
    assert env.should_ask_human("web.navigate") is False
