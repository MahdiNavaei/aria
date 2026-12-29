from __future__ import annotations

from aria.core.brain.state_sufficiency_config import load_state_sufficiency_config


def test_phase54_config_safe_defaults_disabled() -> None:
    cfg = load_state_sufficiency_config({})
    assert cfg.enabled is False
    assert cfg.rollout_mode == 'disabled'
    assert cfg.diagnostics_mode == 'compact'
    assert cfg.profile_policies


def test_phase54_config_sanitizes_invalid_values_and_modes() -> None:
    cfg = load_state_sufficiency_config({
        'enabled': True,
        'rollout_mode': 'WRONG',
        'diagnostics_mode': 'boom',
        'max_assessment_age_ms': -5,
        'payload_diagnostics_max_bytes': 'x',
        'payload_max_list_items': 99999,
        'payload_max_str_chars': 3,
        'profile_policies': {
            'SEARCH_RESULTS_READY': {
                'sufficient_score': 2,
                'confidence_min': -1,
                'signal_weights': {'result_count': 'bad', 'skeleton_count': -9},
                'required_signals': ['result_count', '', None],
            }
        }
    })
    assert cfg.rollout_mode == 'disabled'
    assert cfg.enabled is False
    assert cfg.diagnostics_mode == 'compact'
    assert cfg.max_assessment_age_ms >= 100
    policy = cfg.policy_for('SEARCH_RESULTS_READY')
    assert 0.0 <= policy.sufficient_score <= 1.0
    assert 0.0 <= policy.confidence_min <= 1.0
    assert 'result_count' in policy.required_signals
    assert policy.signal_weights['skeleton_count'] >= -5.0


def test_phase54_config_strict_active_guarded_zero_budget_gets_safe_budget() -> None:
    cfg = load_state_sufficiency_config({
        'enabled': True,
        'rollout_mode': 'active_guarded',
        'strict_mode': True,
        'reassess_budget': 0,
    })
    assert cfg.enabled is True
    assert cfg.rollout_mode == 'active_guarded'
    assert cfg.reassess_budget >= 1


def test_phase54_config_fingerprint_deterministic() -> None:
    c1 = load_state_sufficiency_config({'enabled': True, 'rollout_mode': 'advisory'})
    c2 = load_state_sufficiency_config({'rollout_mode': 'advisory', 'enabled': True})
    assert c1.config_fingerprint() == c2.config_fingerprint()
