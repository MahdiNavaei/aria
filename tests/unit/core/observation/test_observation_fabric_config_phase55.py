from __future__ import annotations

from aria.core.observation.observation_fabric_config import load_observation_fabric_config


def test_phase55_config_defaults_disabled_safe() -> None:
    cfg = load_observation_fabric_config({})
    assert cfg.enabled is False
    assert cfg.rollout_mode == 'disabled'
    assert cfg.capture_policy.repeated_capture_count == 1


def test_phase55_config_user_prefs_load_and_sanitize_invalids() -> None:
    cfg = load_observation_fabric_config(
        {
            'user_preferences': {
                'observation_fabric_phase55': {
                    'enabled': True,
                    'rollout_mode': 'active_guarded',
                    'capture_policy': {
                        'repeated_capture_strategy': 'bounded',
                        'repeated_capture_count': 999,
                        'payload_max_bytes': 10,
                        'payload_max_str_chars': 99999,
                        'redaction_mode': 'weird',
                    },
                }
            }
        }
    )
    assert cfg.enabled is True
    assert cfg.capture_policy.repeated_capture_count == 5
    assert cfg.capture_policy.payload_max_bytes >= 512
    assert cfg.capture_policy.payload_max_str_chars <= 8192
    assert cfg.capture_policy.redaction_mode == 'standard'


def test_phase55_config_deterministic_fingerprint_for_reordered_input() -> None:
    a = load_observation_fabric_config({'enabled': True, 'rollout_mode': 'advisory'})
    b = load_observation_fabric_config({'rollout_mode': 'advisory', 'enabled': True})
    assert a.config_fingerprint() == b.config_fingerprint()


def test_phase55_config_strict_mode_disabled_rollout_safely_sanitized() -> None:
    cfg = load_observation_fabric_config({'enabled': False, 'rollout_mode': 'disabled', 'strict_mode': True})
    assert cfg.capture_policy.strict_mode is False
