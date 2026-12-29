"""Tests for Knowledge Decay & Forgetting."""

from __future__ import annotations

from aria.decay import KnowledgeDecayManager
from aria.decay.decay import DecayEngine
from aria.decay.forgetting import ForgettingEngine
from aria.decay.quarantine import QuarantineManager
from aria.decay.relearning import RelearningGate
from aria.decay.schema import (
    DecaySignal,
    ForgettingTrigger,
    KnowledgeCategory,
    KnowledgeState,
    KnowledgeUnit,
)


def _unit(cat: KnowledgeCategory = KnowledgeCategory.SKILL, conf: float = 1.0) -> KnowledgeUnit:
    return KnowledgeUnit(knowledge_id="k1", category=cat, confidence=conf)


# ---------------------------------------------------------------------------
# Decay
# ---------------------------------------------------------------------------


def test_linear_decay_skill() -> None:
    eng = DecayEngine()
    u = _unit(KnowledgeCategory.SKILL, 1.0)
    u = eng.apply_decay(u, DecaySignal.REPEATED_FAILURE)
    assert u.confidence < 1.0
    assert DecaySignal.REPEATED_FAILURE in u.decay_signals


def test_exponential_decay_memory() -> None:
    eng = DecayEngine()
    u = _unit(KnowledgeCategory.EPISODIC_MEMORY, 0.8)
    u = eng.apply_decay(u, DecaySignal.TIME_BASED)
    assert u.confidence < 0.8


def test_step_decay_locator() -> None:
    eng = DecayEngine()
    u = _unit(KnowledgeCategory.UI_LOCATOR, 1.0)
    u = eng.apply_decay(u, DecaySignal.REPEATED_FAILURE)
    assert u.confidence < 1.0
    # Step decay drops more aggressively
    assert u.confidence <= 0.5


def test_decay_does_not_go_below_threshold() -> None:
    eng = DecayEngine()
    u = _unit(KnowledgeCategory.SKILL, 0.25)
    u = eng.apply_decay(u, DecaySignal.REPEATED_FAILURE)
    assert u.confidence >= 0.2  # threshold_forget for skill


def test_signal_not_applicable_no_change() -> None:
    eng = DecayEngine()
    u = _unit(KnowledgeCategory.SKILL, 1.0)
    u = eng.apply_decay(u, DecaySignal.INACTIVITY)  # Not in skill signals
    assert u.confidence == 1.0


def test_time_decay_check() -> None:
    eng = DecayEngine()
    u = _unit()
    u.last_validated = None
    assert eng.check_time_decay(u) == DecaySignal.TIME_BASED


# ---------------------------------------------------------------------------
# Quarantine
# ---------------------------------------------------------------------------


def test_quarantine_below_threshold() -> None:
    mgr = QuarantineManager()
    u = _unit(KnowledgeCategory.SKILL, 0.3)  # Below 0.4
    assert mgr.check_quarantine(u) is True


def test_quarantine_above_threshold() -> None:
    mgr = QuarantineManager()
    u = _unit(KnowledgeCategory.SKILL, 0.8)
    assert mgr.check_quarantine(u) is False


def test_quarantine_blocks_auto_execution() -> None:
    mgr = QuarantineManager()
    u = _unit()
    u = mgr.quarantine(u)
    assert u.state == KnowledgeState.QUARANTINED
    assert mgr.is_auto_executable(u) is False
    assert mgr.allow_hitl_execution(u) is True


# ---------------------------------------------------------------------------
# Forgetting
# ---------------------------------------------------------------------------


def test_forget_confidence_threshold() -> None:
    eng = ForgettingEngine()
    u = _unit(KnowledgeCategory.SKILL, 0.15)  # Below 0.2
    assert eng.check_trigger(u, ForgettingTrigger.CONFIDENCE_THRESHOLD) is True


def test_forget_user_reset() -> None:
    eng = ForgettingEngine()
    u = _unit()
    assert eng.check_trigger(u, ForgettingTrigger.USER_RESET, {"user_reset": True}) is True


def test_forget_action() -> None:
    eng = ForgettingEngine()
    u = _unit()
    u = eng.forget(u, ForgettingTrigger.EXPLICIT_FORGET)
    assert u.state == KnowledgeState.FORGOTTEN
    assert u.metadata.get("forgetting_trigger") == "explicit_forget"


# ---------------------------------------------------------------------------
# Relearning
# ---------------------------------------------------------------------------


def test_relearn_not_forgotten() -> None:
    gate = RelearningGate()
    u = _unit()
    ok, _ = gate.check_eligibility(u)
    assert ok is False


def test_relearn_eligible() -> None:
    gate = RelearningGate()
    u = _unit()
    u.state = KnowledgeState.FORGOTTEN
    ok, _ = gate.check_eligibility(u, {
        "explicit_relearn_request": True,
        "trust_level": 0.8,
        "fresh_successful_execution": True,
    })
    assert ok is True


def test_relearn_starts_min_confidence() -> None:
    gate = RelearningGate()
    u = _unit()
    u.state = KnowledgeState.FORGOTTEN
    u = gate.start_relearning(u)
    assert u.confidence == 0.2
    assert u.state == KnowledgeState.RELEARNING


# ---------------------------------------------------------------------------
# Manager (integration)
# ---------------------------------------------------------------------------


def test_manager_decay_and_quarantine() -> None:
    mgr = KnowledgeDecayManager()
    u = _unit(KnowledgeCategory.SKILL, 0.5)
    u = mgr.process_decay_signal(u, DecaySignal.REPEATED_FAILURE)
    # 0.5 - 0.15 = 0.35 < 0.4 threshold -> quarantined
    assert u.state == KnowledgeState.QUARANTINED


def test_manager_forgetting() -> None:
    mgr = KnowledgeDecayManager()
    u = _unit()
    u = mgr.process_forgetting_trigger(u, ForgettingTrigger.USER_RESET, {"user_reset": True})
    assert u.state == KnowledgeState.FORGOTTEN


def test_manager_relearning() -> None:
    mgr = KnowledgeDecayManager()
    u = _unit()
    u.state = KnowledgeState.FORGOTTEN
    ok, u = mgr.process_relearning(u, {
        "explicit_relearn_request": True,
        "trust_level": 0.8,
        "fresh_successful_execution": True,
    })
    assert ok is True
    assert u.state == KnowledgeState.RELEARNING
