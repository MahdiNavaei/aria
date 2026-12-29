from __future__ import annotations

import json
from pathlib import Path

from aria.core.eval.metrics import AgentOSMetric, AgentOSMetricsEmitter


def _required_fields_from_schema(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    required = payload.get("required", [])
    return [str(item) for item in required]


def test_metric_event_matches_schema_required_fields() -> None:
    emitter = AgentOSMetricsEmitter(anonymize_user_id=True)
    event = emitter.emit_metric(
        metric_name=AgentOSMetric.TASK_SUCCESS_RATE,
        metric_value=0.9,
        user_id="user-1",
        run_id="run-1",
        step_id="step-1",
        agent_role="planner",
        payload={"ok": True},
    )
    assert event is not None

    schema_path = Path("src/aria/core/events/schemas/agent_os_metric_event.schema.json")
    required = _required_fields_from_schema(schema_path)
    event_dict = event.model_dump(mode="json")

    for field in required:
        assert field in event_dict
    assert event_dict["agent_role"] == "planner"
    assert event_dict["user_id"].startswith("user_")


def test_metric_emission_is_idempotent_for_same_step_key() -> None:
    emitter = AgentOSMetricsEmitter(anonymize_user_id=False)
    first = emitter.emit_metric(
        metric_name=AgentOSMetric.INTERVENTION_RATE,
        metric_value=0.25,
        user_id="u2",
        run_id="run-2",
        step_id="step-2",
        payload={"interventions": 1, "actions": 4},
    )
    second = emitter.emit_metric(
        metric_name=AgentOSMetric.INTERVENTION_RATE,
        metric_value=0.25,
        user_id="u2",
        run_id="run-2",
        step_id="step-2",
        payload={"interventions": 1, "actions": 4},
    )
    assert first is not None
    assert second is None

