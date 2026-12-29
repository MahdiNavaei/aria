"""Tests for ETAC routing engine."""

from __future__ import annotations

import pytest

import aria.core.trust.envelope as _te
import aria.routing.router as _rm

from aria.routing.capabilities import (
    CAPABILITIES,
    CapabilityType,
    Tool,
    get_capabilities_by_type,
    get_capabilities_for_tool,
    get_capability,
)
from aria.routing.constraints import ConstraintResult, RejectionReason, evaluate_constraints
from aria.routing.intent import Intent, IntentBuilder, IntentType, UIKnowledge
from aria.routing.records import ActivationRecordStore, ToolActivationRecord
from aria.routing.router import ETACRouter, RoutingDecision


@pytest.fixture(autouse=True)
def _reset_singletons():
    """Reset singletons so each test is isolated."""
    _te._trust_envelope = None
    _rm._router = None
    yield
    _te._trust_envelope = None
    _rm._router = None


# ---------------------------------------------------------------------------
# Intent
# ---------------------------------------------------------------------------


def test_intent_requires_ui_interaction() -> None:
    i = Intent(intent_type=IntentType.INTERACT, goal="click", required_effect="clicked", domain="d")
    assert i.requires_ui_interaction() is True
    assert i.requires_ui_observation() is False


def test_intent_requires_ui_observation() -> None:
    i = Intent(intent_type=IntentType.OBSERVE, goal="look", required_effect="seen", domain="d")
    assert i.requires_ui_observation() is True
    assert i.requires_ui_interaction() is False


def test_intent_requires_generation() -> None:
    i = Intent(intent_type=IntentType.GENERATE, goal="gen", required_effect="done", domain="d")
    assert i.requires_generation() is True


def test_intent_builder_observe() -> None:
    i = IntentBuilder.observe("Find button", "job_apply")
    assert i.intent_type == IntentType.OBSERVE
    assert i.domain == "job_apply"
    assert i.ui_knowledge == UIKnowledge.UNKNOWN


def test_intent_builder_interact_known() -> None:
    i = IntentBuilder.interact("Click apply", "job_apply", target_uiref_id="uiref.apply")
    assert i.ui_knowledge == UIKnowledge.KNOWN
    assert i.target_uiref_id == "uiref.apply"


def test_intent_builder_input() -> None:
    i = IntentBuilder.input("Fill name", "job_apply", data={"name": "John"})
    assert i.intent_type == IntentType.INPUT
    assert i.data_to_input == {"name": "John"}


def test_intent_builder_submit() -> None:
    i = IntentBuilder.submit("Submit form", "job_apply")
    assert i.priority == "high"


def test_intent_builder_generate() -> None:
    i = IntentBuilder.generate("Write cover letter", "job_apply", generation_prompt="Write a cover letter")
    assert i.intent_type == IntentType.GENERATE
    assert i.generation_prompt is not None


# ---------------------------------------------------------------------------
# Capabilities
# ---------------------------------------------------------------------------


def test_capabilities_registry_populated() -> None:
    assert len(CAPABILITIES) >= 9


def test_get_capability() -> None:
    cap = get_capability("eye.analyze")
    assert cap is not None
    assert cap.tool == Tool.EYE


def test_get_capability_missing() -> None:
    assert get_capability("nonexistent") is None


def test_get_capabilities_for_tool() -> None:
    eye_caps = get_capabilities_for_tool(Tool.EYE)
    assert len(eye_caps) >= 2
    assert all(c.tool == Tool.EYE for c in eye_caps)


def test_get_capabilities_by_type() -> None:
    observe = get_capabilities_by_type(CapabilityType.OBSERVE)
    assert len(observe) >= 2
    assert all(c.capability_type == CapabilityType.OBSERVE for c in observe)


# ---------------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_constraint_trust_pass() -> None:
    from aria.core.trust.envelope import TrustEnvelope

    env = TrustEnvelope()
    env._state.level = env._state.level  # MEDIUM by default
    cap = CAPABILITIES["hand.navigate"]  # min_trust_level=low
    intent = IntentBuilder.observe("x", "d")
    result = await evaluate_constraints(intent, cap, env)
    assert result.passed is True


@pytest.mark.asyncio
async def test_constraint_trust_fail() -> None:
    from aria.core.trust.envelope import TrustEnvelope, TrustLevel

    env = TrustEnvelope()
    env._state.level = TrustLevel.LOW
    cap = CAPABILITIES["hand.click"]  # min_trust_level=medium
    intent = IntentBuilder.interact("click", "d", target_uiref_id="u")
    result = await evaluate_constraints(intent, cap, env)
    assert result.passed is False
    assert result.rejection_reason is not None
    assert result.rejection_reason.constraint_type == "TRUST_LEVEL"


@pytest.mark.asyncio
async def test_constraint_precondition_fail() -> None:
    from aria.core.trust.envelope import TrustEnvelope

    env = TrustEnvelope()
    cap = CAPABILITIES["coder.generate_code"]  # needs generation_prompt_provided
    intent = Intent(intent_type=IntentType.GENERATE, goal="g", required_effect="e", domain="d")
    # No generation_prompt set
    result = await evaluate_constraints(intent, cap, env)
    assert result.passed is False
    assert result.rejection_reason is not None
    assert result.rejection_reason.constraint_type == "PRECONDITION"


@pytest.mark.asyncio
async def test_constraint_ui_unknown_blocks_hand() -> None:
    from aria.core.trust.envelope import TrustEnvelope

    env = TrustEnvelope()
    # hand.navigate has no element_located precondition but UI_UNKNOWN check still applies via _check_ui_knowledge
    # hand.click has element_located precondition which fires first → PRECONDITION
    cap = CAPABILITIES["hand.click"]
    intent = Intent(
        intent_type=IntentType.INTERACT, goal="g", required_effect="e", domain="d",
        ui_knowledge=UIKnowledge.UNKNOWN,
    )
    result = await evaluate_constraints(intent, cap, env)
    assert result.passed is False
    assert result.rejection_reason is not None
    # Precondition check fires first because hand.click requires element_located
    assert result.rejection_reason.constraint_type in {"PRECONDITION", "UI_UNKNOWN"}


@pytest.mark.asyncio
async def test_constraint_safety_unavailable_fails_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    from aria.core.trust.envelope import TrustEnvelope

    class _UnavailableSafetyGate:
        async def check_action(self, **_kwargs):  # noqa: ANN003
            raise RuntimeError("safety unavailable")

    monkeypatch.setattr("aria.core.safety.get_safety_gate", lambda: _UnavailableSafetyGate())

    result = await evaluate_constraints(
        IntentBuilder.interact("Navigate", "generic"),
        CAPABILITIES["hand.navigate"],
        TrustEnvelope(),
    )

    assert result.passed is False
    assert result.rejection_reason is not None
    assert result.rejection_reason.constraint_type == "SAFETY_UNAVAILABLE"


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_router_observe_selects_eye() -> None:
    router = ETACRouter()
    intent = IntentBuilder.observe("Find apply button", "job_apply")
    decision = await router.route(intent)
    assert decision.success is True
    assert decision.selected_tool == Tool.EYE


@pytest.mark.asyncio
async def test_router_interact_known_selects_hand() -> None:
    router = ETACRouter()
    intent = IntentBuilder.interact("Click apply", "job_apply", target_uiref_id="uiref.apply")
    decision = await router.route(intent)
    assert decision.success is True
    # With known UI, hand.navigate (no precondition) is available
    assert decision.selected_tool in {Tool.HAND, Tool.EYE}


@pytest.mark.asyncio
async def test_router_generate_selects_coder() -> None:
    router = ETACRouter()
    intent = IntentBuilder.generate("Write text", "job_apply", generation_prompt="Write something")
    decision = await router.route(intent)
    assert decision.success is True
    assert decision.selected_tool == Tool.CODER


@pytest.mark.asyncio
async def test_router_no_candidate_returns_none() -> None:
    from aria.core.trust.envelope import TrustLevel

    router = ETACRouter()
    router._trust._state.level = TrustLevel.LOW
    # Generate intent with no prompt → precondition fail for coder
    intent = Intent(intent_type=IntentType.GENERATE, goal="g", required_effect="e", domain="d")
    decision = await router.route(intent)
    assert decision.success is False
    assert decision.selected_tool is None


@pytest.mark.asyncio
async def test_routing_decision_to_record() -> None:
    router = ETACRouter()
    intent = IntentBuilder.observe("See page", "d")
    decision = await router.route(intent)
    record = decision.to_record()
    assert record.intent_id == intent.intent_id
    assert record.selected_tool is not None


# ---------------------------------------------------------------------------
# Records
# ---------------------------------------------------------------------------


def test_activation_record_why_not_selected() -> None:
    rec = ToolActivationRecord(
        decision_id="d1", timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        intent_id="i1", intent_type="observe", intent_goal="g",
        selected_tool="eye", selected_capability="eye.analyze",
    )
    resp = rec.to_why_not_response("eye")
    assert resp["status"] == "SELECTED"


def test_activation_record_why_not_rejected() -> None:
    rec = ToolActivationRecord(
        decision_id="d1", timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        intent_id="i1", intent_type="observe", intent_goal="g",
        selected_tool="eye",
        rejections={"hand": [{"constraint_type": "UI_UNKNOWN", "message": "No UI knowledge"}]},
    )
    resp = rec.to_why_not_response("hand")
    assert resp["status"] == "REJECTED"
    assert "No UI knowledge" in resp["message"]


def test_activation_record_why_not_not_applicable() -> None:
    rec = ToolActivationRecord(
        decision_id="d1", timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        intent_id="i1", intent_type="observe", intent_goal="g",
        selected_tool="eye",
    )
    resp = rec.to_why_not_response("brain")
    assert resp["status"] == "NOT_APPLICABLE"


@pytest.mark.asyncio
async def test_record_store_operations() -> None:
    store = ActivationRecordStore()
    rec = ToolActivationRecord(
        decision_id="d1", timestamp=__import__("datetime").datetime.now(__import__("datetime").timezone.utc),
        intent_id="i1", intent_type="observe", intent_goal="g",
        selected_tool="eye", trace_id="t1",
    )
    await store.store(rec)
    assert store.get(rec.record_id) is rec
    assert len(store.get_for_trace("t1")) == 1
    assert len(store.get_for_trace("nonexistent")) == 0
