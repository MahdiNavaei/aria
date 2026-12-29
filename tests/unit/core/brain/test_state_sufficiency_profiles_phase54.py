from __future__ import annotations

from aria.core.brain.state_sufficiency_profiles import (
    StateSufficiencyProfile,
    default_profile_required_signals,
    default_profile_thresholds,
    default_profile_weights,
    infer_profile_from_capability,
    profile_environment_hint,
)


def test_phase54_profiles_have_environment_hints_and_defaults() -> None:
    for profile in StateSufficiencyProfile:
        assert profile_environment_hint(profile)
        thresholds = default_profile_thresholds(profile)
        assert 0 <= thresholds['sufficient_score'] <= 1
        assert 0 <= thresholds['confidence_min'] <= 1
        assert isinstance(default_profile_required_signals(profile), list)
        assert isinstance(default_profile_weights(profile), dict)


def test_phase54_profile_inference_from_capability() -> None:
    assert infer_profile_from_capability('web.extract').value == 'LIST_EXTRACT_READY'
    assert infer_profile_from_capability('web.navigate').value == 'DETAIL_VIEW_READY'
    assert infer_profile_from_capability('cursor.run_command').value == 'CLI_COMMAND_SETTLED'
    assert infer_profile_from_capability('document.parse').value == 'FILE_READ_PARSEABLE'
