from __future__ import annotations

import pytest

from aria.eval_harness.models import EvalScenario


def test_phase7_golden_scenario_requires_trace_id() -> None:
    with pytest.raises(ValueError, match="requires golden_trace_id"):
        EvalScenario.model_validate(
            {
                "id": "invalid_golden",
                "name": "Invalid",
                "scenario_type": "golden",
                "task_prompt": "x",
            },
        )


def test_phase7_scenario_id_must_not_be_empty() -> None:
    with pytest.raises(ValueError, match="scenario id must not be empty"):
        EvalScenario.model_validate(
            {
                "id": " ",
                "name": "Invalid",
                "scenario_type": "matrix",
                "task_prompt": "x",
            },
        )
