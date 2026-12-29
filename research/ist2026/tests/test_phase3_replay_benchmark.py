import asyncio

from research.ist2026.scripts.run_phase3_replay_benchmark import run_case


def test_fault_replay_reexecutes_and_suppresses_side_effects():
    row = asyncio.run(run_case("F3_wrong_capability"))
    assert row["first_divergence_exact"] is True
    assert row["side_effect_suppressed"] is True
    assert row["status"] == "diverged"
