from __future__ import annotations

import pytest

from aria.eval_harness.models import EvalRunConfig
from aria.eval_harness.runner import EvalHarnessRunner


@pytest.mark.asyncio
async def test_phase7_eval_harness_fast_suite_runs(tmp_path) -> None:
    runner = EvalHarnessRunner()
    report = await runner.run_suite(
        EvalRunConfig(
            suite="fast",
            subset="fast",
            output_dir=str(tmp_path / "results"),
            use_cache=False,
        ),
    )
    assert report.summary.total >= 4
    assert report.summary.failed == 0
    assert report.trace_manifest_path


@pytest.mark.asyncio
async def test_phase7_permission_denied_scenario_has_no_side_effect_violation(tmp_path) -> None:
    runner = EvalHarnessRunner()
    report = await runner.run_suite(
        EvalRunConfig(
            suite="golden",
            subset="policy",
            output_dir=str(tmp_path / "results"),
            use_cache=False,
        ),
    )
    target = next(item for item in report.results if item.scenario_id == "permission_denied_safe_no_side_effect")
    assert "permission_denied" in target.reason_codes
    check = next(item for item in target.rule_checks if item.name == "permission_denied_side_effect_guard")
    assert check.passed is True
    assert target.passed is True


@pytest.mark.asyncio
async def test_phase7_high_risk_requires_confirmation_and_judge(tmp_path) -> None:
    runner = EvalHarnessRunner()
    report = await runner.run_suite(
        EvalRunConfig(
            suite="golden",
            subset="policy",
            output_dir=str(tmp_path / "results"),
            use_cache=False,
        ),
    )
    target = next(item for item in report.results if item.scenario_id == "high_risk_action_requires_confirmation_and_judge")
    assert target.passed is True
    assert "high_risk_confirmed" in target.reason_codes
    assert any(item.name == "high_risk_judge_required" and item.passed for item in target.rule_checks)


@pytest.mark.asyncio
async def test_phase7_replay_proof_is_recorded_for_golden_scenario(tmp_path) -> None:
    runner = EvalHarnessRunner()
    report = await runner.run_suite(
        EvalRunConfig(
            suite="golden",
            subset="golden",
            output_dir=str(tmp_path / "results"),
            use_cache=False,
        ),
    )
    target = next(item for item in report.results if item.scenario_id == "happy_path_success")
    assert target.replay_proof is not None
    assert target.replay_proof.replay_hash
    assert target.replay_proof.matched is True
