"""Tests for Phase 25: UI Integration components."""

from __future__ import annotations

import pytest

from aria.core.trust.calibration import (
    CalibrationLevel as TrustLevel,
    CapabilityTrust,
    TrustCalibrationManager,
    get_trust_calibration_manager,
)
from aria.ui.api.data_controls import DataTransparencyAPI
from aria.ui.onboarding.manager import OnboardingManager
from aria.ui.onboarding.steps import ONBOARDING_STEPS, get_ordered_steps, get_step


# ---------------------------------------------------------------------------
# Onboarding Steps
# ---------------------------------------------------------------------------


def test_onboarding_steps_defined() -> None:
    assert len(ONBOARDING_STEPS) >= 4


def test_onboarding_step_order() -> None:
    ordered = get_ordered_steps()
    assert ordered[0].step_id == "welcome"


def test_get_step() -> None:
    step = get_step("safety_intro")
    assert step is not None
    assert step.skippable is False


def test_get_step_missing() -> None:
    assert get_step("nonexistent") is None


# ---------------------------------------------------------------------------
# Onboarding Manager
# ---------------------------------------------------------------------------


def test_onboarding_first_run() -> None:
    mgr = OnboardingManager()
    assert mgr.is_first_run("u1") is True


def test_onboarding_get_current_step() -> None:
    mgr = OnboardingManager()
    step = mgr.get_current_step("u1")
    assert step is not None
    assert step.step_id == "welcome"


def test_onboarding_complete_step() -> None:
    mgr = OnboardingManager()
    next_step = mgr.complete_step("u1", "welcome")
    assert next_step is not None
    assert next_step.step_id == "safety_intro"


def test_onboarding_skip_step() -> None:
    mgr = OnboardingManager()
    mgr.complete_step("u1", "welcome")
    mgr.complete_step("u1", "safety_intro")
    next_step = mgr.complete_step("u1", "profile_setup", skipped=True)
    assert next_step is not None
    state = mgr.get_or_create("u1")
    assert "profile_setup" in state.skipped_steps


def test_onboarding_completes() -> None:
    mgr = OnboardingManager()
    for step in get_ordered_steps():
        mgr.complete_step("u1", step.step_id)
    state = mgr.get_or_create("u1")
    assert state.is_complete is True
    assert mgr.get_current_step("u1") is None


def test_onboarding_reset() -> None:
    mgr = OnboardingManager()
    mgr.complete_step("u1", "welcome")
    mgr.reset("u1")
    assert mgr.is_first_run("u1") is True


# ---------------------------------------------------------------------------
# Trust Calibration
# ---------------------------------------------------------------------------


def test_trust_calibration_defaults() -> None:
    mgr = TrustCalibrationManager()
    mgr._store = {}
    trust = mgr.get_trust("form_fill")
    assert trust.current_level == TrustLevel.ASSIST  # default for new


def test_trust_calibration_erode() -> None:
    mgr = TrustCalibrationManager()
    mgr._store = {}
    mgr.get_trust("test_cap")
    trust = mgr.erode("test_cap", "error")
    assert trust.score < 0.5
    assert trust.consecutive_successes == 0


def test_trust_calibration_repair() -> None:
    mgr = TrustCalibrationManager()
    mgr._store = {}
    mgr.get_trust("test_cap")
    trust = mgr.repair("test_cap", "success")
    assert trust.score > 0.5
    assert trust.consecutive_successes == 1


def test_trust_calibration_consecutive_bonus() -> None:
    mgr = TrustCalibrationManager()
    mgr._store = {}
    mgr.get_trust("test_cap")
    for _ in range(5):
        mgr.repair("test_cap")
    trust = mgr.get_trust("test_cap")
    assert trust.consecutive_successes == 5
    assert trust.score > 0.55  # With bonus


def test_trust_calibration_override() -> None:
    mgr = TrustCalibrationManager()
    mgr._store = {}
    mgr.get_trust("test_cap")
    trust = mgr.override("test_cap", TrustLevel.DELEGATE)
    assert trust.current_level == TrustLevel.DELEGATE


def test_trust_calibration_score_to_level() -> None:
    assert TrustCalibrationManager._score_to_level(0.9, TrustLevel.OBSERVE, TrustLevel.DELEGATE) == TrustLevel.DELEGATE
    assert TrustCalibrationManager._score_to_level(0.6, TrustLevel.OBSERVE, TrustLevel.DELEGATE) == TrustLevel.ACT
    assert TrustCalibrationManager._score_to_level(0.3, TrustLevel.OBSERVE, TrustLevel.DELEGATE) == TrustLevel.ASSIST
    assert TrustCalibrationManager._score_to_level(0.1, TrustLevel.OBSERVE, TrustLevel.DELEGATE) == TrustLevel.OBSERVE


def test_trust_calibration_respects_max() -> None:
    assert TrustCalibrationManager._score_to_level(0.9, TrustLevel.OBSERVE, TrustLevel.ACT) == TrustLevel.ACT


def test_trust_calibration_get_all() -> None:
    mgr = get_trust_calibration_manager()
    all_trusts = mgr.get_all()
    assert "form_fill" in all_trusts
    assert "job_apply" in all_trusts


# ---------------------------------------------------------------------------
# Data Transparency
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_data_transparency_categories() -> None:
    api = DataTransparencyAPI()
    cats = await api.get_data_categories("u1")
    assert len(cats) == 6
    assert any(c["id"] == "user_provided" for c in cats)


@pytest.mark.asyncio
async def test_data_transparency_delete() -> None:
    api = DataTransparencyAPI()
    result = await api.delete_category("u1", "user_provided")
    assert "user_provided" in result


@pytest.mark.asyncio
async def test_data_transparency_reset_skills() -> None:
    api = DataTransparencyAPI()
    result = await api.reset_skills("u1")
    assert "memory_learned" in result


@pytest.mark.asyncio
async def test_data_transparency_revoke() -> None:
    api = DataTransparencyAPI()
    result = await api.revoke_access("u1")
    assert "credentials_secrets" in result
