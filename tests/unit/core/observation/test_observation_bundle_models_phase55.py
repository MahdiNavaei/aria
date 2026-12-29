from __future__ import annotations

from aria.core.observation.observation_bundle_models import ObservationBundle, ObservationChannel, ObservationSignalRecord


def test_phase55_bundle_models_minimal_valid() -> None:
    sig = ObservationSignalRecord(key='result_count', value=10, value_type='int', source_channel='web_dom')
    ch = ObservationChannel(channel_type='web_dom', signals=[sig])
    bundle = ObservationBundle(environment_family='web', channels=[ch])
    dumped = bundle.model_dump(mode='json')
    assert dumped['environment_family'] == 'web'
    assert dumped['channels'][0]['signals'][0]['key'] == 'result_count'


def test_phase55_bundle_optional_fields_default_none_or_empty() -> None:
    b = ObservationBundle()
    assert b.compact_summary is None
    assert b.verbose_diagnostics is None
    assert isinstance(b.truncation, dict)
