from __future__ import annotations

from pathlib import Path

from scripts.engine.models import RetryPolicy, ScenarioExecution, ScenarioSpec
from scripts.engine.spec_loader import load_specs
from scripts.engine.triage import build_triage_result
from scripts.engine.validators import run_validators


def _spec() -> ScenarioSpec:
    return ScenarioSpec(
        scenario_id="scenario-x",
        name="Scenario X",
        description="unit-test",
        module="scenario01_desktop_doc",
        preconditions={"tenant_id": "tenant-a"},
        steps=[],
        validators={
            "artifact": {"required_files": [], "required_json_fields": {}},
            "kafka": {
                "required_event_types": ["session.started", "session.ended"],
                "required_envelope_fields": [
                    "event_type",
                    "run_id",
                    "correlation_id",
                    "tenant_id",
                    "idempotency_key",
                    "timestamp",
                ],
                "ordered": True,
                "unique_event_types": ["session.ended"],
            },
            "ws": {
                "required_event_types": ["session.started", "session.ended"],
                "ordered": True,
                "unique_event_types": ["session.ended"],
            },
            "db": {
                "required_fields": [
                    "run_id",
                    "tenant_id",
                    "status",
                    "terminal_reason",
                    "artifacts",
                    "updated_at",
                ],
                "allowed_terminal_statuses": ["completed"],
                "enforce_terminal_alignment": True,
            },
        },
        timeouts={"scenario_seconds": 10},
        retry=RetryPolicy(max_retries=2, stop_on_repeated_failure=True),
        evidence={},
        source_path=Path("spec.yaml"),
    )


def test_phase6_loader_finds_specs() -> None:
    spec_dir = Path("docs/Persian/QA/report/Phase-06-Scenario-Engine/artifacts/engine/specs")
    specs = load_specs(spec_dir)
    ids = {item.scenario_id for item in specs}
    assert len(specs) >= 6
    assert {
        "scenario-01",
        "scenario-02",
        "scenario-03",
        "scenario-04",
        "scenario-05",
        "scenario-06",
    }.issubset(ids)


def test_phase6_trige_maps_kafka_duplicate() -> None:
    triage = build_triage_result(
        scenario_id="scenario-x",
        attempt_kind="baseline",
        attempt_index=1,
        runtime_success=False,
        runtime_error="",
        validator_results=[
            run_validators(
                spec=_spec(),
                execution=ScenarioExecution(
                    artifact_files=[],
                    kafka_trace=[
                        {
                            "event_type": "session.started",
                            "run_id": "r1",
                            "correlation_id": "c1",
                            "tenant_id": "tenant-a",
                            "idempotency_key": "k1",
                            "timestamp": "2026-01-01T00:00:00+00:00",
                        },
                        {
                            "event_type": "session.ended",
                            "run_id": "r1",
                            "correlation_id": "c1",
                            "tenant_id": "tenant-a",
                            "idempotency_key": "k2",
                            "timestamp": "2026-01-01T00:00:01+00:00",
                        },
                        {
                            "event_type": "session.ended",
                            "run_id": "r1",
                            "correlation_id": "c1",
                            "tenant_id": "tenant-a",
                            "idempotency_key": "k3",
                            "timestamp": "2026-01-01T00:00:02+00:00",
                        },
                    ],
                    ws_trace=[
                        {"type": "session.started"},
                        {"type": "session.ended"},
                    ],
                    db_snapshot={
                        "run_id": "r1",
                        "tenant_id": "tenant-a",
                        "status": "completed",
                        "terminal_reason": "completed",
                        "artifacts": [],
                        "updated_at": "2026-01-01T00:00:03+00:00",
                    },
                ),
                attempt_dir=Path("."),
            )[1],
        ],
    )
    assert triage.triage_code == "F-KAFKA-DUPE"


def test_phase6_db_tenant_mismatch_detected() -> None:
    results = run_validators(
        spec=_spec(),
        execution=ScenarioExecution(
            artifact_files=[],
            kafka_trace=[
                {
                    "event_type": "session.started",
                    "run_id": "r1",
                    "correlation_id": "c1",
                    "tenant_id": "tenant-a",
                    "idempotency_key": "k1",
                    "timestamp": "2026-01-01T00:00:00+00:00",
                },
                {
                    "event_type": "session.ended",
                    "run_id": "r1",
                    "correlation_id": "c1",
                    "tenant_id": "tenant-a",
                    "idempotency_key": "k2",
                    "timestamp": "2026-01-01T00:00:01+00:00",
                },
            ],
            ws_trace=[{"type": "session.started"}, {"type": "session.ended"}],
            db_snapshot={
                "run_id": "r1",
                "tenant_id": "tenant-b",
                "status": "completed",
                "terminal_reason": "completed",
                "artifacts": [],
                "updated_at": "2026-01-01T00:00:03+00:00",
            },
        ),
        attempt_dir=Path("."),
    )
    db = next(item for item in results if item.name == "db")
    assert db.passed is False
    assert any("tenant mismatch" in failure for failure in db.failures)
