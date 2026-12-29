from __future__ import annotations

from aria.eval_harness.replay import replay_fixture_file_sync


def test_phase7_replay_hash_is_deterministic_for_fixture() -> None:
    fixture = "evals/golden/traces/happy_path_trace.json"
    _, hash_a = replay_fixture_file_sync(fixture)
    _, hash_b = replay_fixture_file_sync(fixture)
    assert hash_a == hash_b
