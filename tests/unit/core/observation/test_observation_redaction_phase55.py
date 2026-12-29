from __future__ import annotations

from aria.core.observation.observation_redaction import redact_observation_value


def test_phase55_redaction_redacts_tokens_deterministically() -> None:
    payload = {'stdout': 'Authorization: Bearer abc123token api_key=SECRET password=hunter2'}
    out1 = redact_observation_value(payload, mode='standard', max_str_chars=200)
    out2 = redact_observation_value(payload, mode='standard', max_str_chars=200)
    assert out1 == out2
    text = out1['stdout']
    assert '[REDACTED]' in text
    assert 'hunter2' not in text


def test_phase55_redaction_none_mode_preserves_text() -> None:
    payload = {'stdout': 'token=abc'}
    out = redact_observation_value(payload, mode='none', max_str_chars=100)
    assert out['stdout'] == 'token=abc'


def test_phase55_redaction_caps_large_strings() -> None:
    out = redact_observation_value({'k': 'x' * 1000}, mode='standard', max_str_chars=64)
    assert len(out['k']) <= 64
