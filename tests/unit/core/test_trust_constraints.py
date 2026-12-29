"""Tests for trust constraints."""

from __future__ import annotations

from aria.core.trust.constraints import (
    HIGH_TRUST_EXECUTION,
    HIGH_TRUST_LEARNING,
    LOW_TRUST_EXECUTION,
    LOW_TRUST_LEARNING,
    MEDIUM_TRUST_EXECUTION,
    MEDIUM_TRUST_LEARNING,
    ActionCategory,
    ExecutionConstraints,
    LearningConstraints,
    get_constraints_for_level,
    get_learning_constraints_for_level,
)
from aria.core.trust.envelope import TrustLevel


# ---------------------------------------------------------------------------
# ExecutionConstraints
# ---------------------------------------------------------------------------


def test_high_trust_allows_reversible() -> None:
    c = HIGH_TRUST_EXECUTION
    assert c.is_allowed(ActionCategory.REVERSIBLE) is True
    assert c.is_allowed(ActionCategory.READ_ONLY) is True
    assert c.is_allowed(ActionCategory.IRREVERSIBLE) is True


def test_high_trust_blocks_financial() -> None:
    c = HIGH_TRUST_EXECUTION
    assert c.is_allowed(ActionCategory.FINANCIAL) is False
    assert c.is_allowed(ActionCategory.DESTRUCTIVE) is False


def test_medium_trust_blocks_irreversible() -> None:
    c = MEDIUM_TRUST_EXECUTION
    assert c.is_allowed(ActionCategory.IRREVERSIBLE) is False


def test_low_trust_only_read_only() -> None:
    c = LOW_TRUST_EXECUTION
    assert c.is_allowed(ActionCategory.READ_ONLY) is True
    assert c.is_allowed(ActionCategory.REVERSIBLE) is False
    assert c.dry_run_mode is True


def test_should_ask_human_medium() -> None:
    c = MEDIUM_TRUST_EXECUTION
    assert c.should_ask_human("job.apply") is True  # IRREVERSIBLE
    assert c.should_ask_human("web.navigate") is False  # READ_ONLY


def test_is_capability_blocked_low() -> None:
    c = LOW_TRUST_EXECUTION
    assert c.is_capability_blocked("web.fill") is True
    assert c.is_capability_blocked("web.submit") is True
    assert c.is_capability_blocked("eye.analyze") is False


def test_get_constraints_for_level() -> None:
    assert get_constraints_for_level(TrustLevel.HIGH).trust_level == TrustLevel.HIGH
    assert get_constraints_for_level(TrustLevel.LOW).trust_level == TrustLevel.LOW


# ---------------------------------------------------------------------------
# LearningConstraints
# ---------------------------------------------------------------------------


def test_high_learning_allows_all() -> None:
    lc = HIGH_TRUST_LEARNING
    assert lc.allow_skill_learning is True
    assert lc.allow_policy_learning is True
    assert lc.require_validation_for_skills is False


def test_medium_learning_requires_validation() -> None:
    lc = MEDIUM_TRUST_LEARNING
    assert lc.allow_skill_learning is True
    assert lc.require_validation_for_skills is True
    assert lc.min_similar_traces_for_skill == 5


def test_low_learning_blocks_all() -> None:
    lc = LOW_TRUST_LEARNING
    assert lc.allow_skill_learning is False
    assert lc.allow_policy_learning is False
    assert lc.allow_uiref_learning is False


def test_get_learning_constraints_for_level() -> None:
    lc = get_learning_constraints_for_level(TrustLevel.MEDIUM)
    assert lc.trust_level == TrustLevel.MEDIUM
