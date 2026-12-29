from __future__ import annotations

import os

import pytest

from aria.eval_harness.models import EvalRunConfig
from aria.eval_harness.runner import EvalHarnessRunner


@pytest.mark.e2e
@pytest.mark.asyncio
async def test_phase7_e2e_eval_run_produces_report_manifest_and_replay(tmp_path) -> None:
    if os.getenv("ARIA_RUN_E2E", "").strip().lower() not in {"1", "true", "yes"}:
        pytest.skip("Set ARIA_RUN_E2E=1 to run Phase7 e2e harness test")

    runner = EvalHarnessRunner()
    report = await runner.run_suite(
        EvalRunConfig(
            suite="nightly",
            subset="full",
            output_dir=str(tmp_path / "results"),
            use_cache=False,
        ),
    )
    assert report.summary.total >= 9
    assert report.trace_manifest_path is not None
    assert report.replay_proof_path is not None
