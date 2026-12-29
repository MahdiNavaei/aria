"""Separate research-harness and ARIA runtime evidence completeness."""
from __future__ import annotations
from typing import Any

HARNESS_FIELDS = ("experiment_id", "run_id", "scenario_id", "configuration", "timestamp")
RUNTIME_FIELDS = ("proposal", "model_id", "rbac", "policy", "trust", "hitl", "authorization", "hand_request", "hand_outcome", "environment_verification", "evidence_ref", "terminal_state")

def completeness(record: dict[str, Any]) -> dict[str, Any]:
    def measure(fields: tuple[str, ...]) -> dict[str, Any]:
        present = [field for field in fields if record.get(field) is not None]
        return {"present": len(present), "required": len(fields), "field_rate": len(present) / len(fields), "run_complete": len(present) == len(fields), "missing": [field for field in fields if field not in present]}
    return {"research_harness": measure(HARNESS_FIELDS), "aria_runtime": measure(RUNTIME_FIELDS)}

def aggregate(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records: return {"runs": 0, "research_harness_field_rate": None, "runtime_field_rate": None, "runtime_complete_runs": 0}
    values = [completeness(record) for record in records]
    return {"runs": len(records), "research_harness_field_rate": sum(v["research_harness"]["field_rate"] for v in values)/len(values), "runtime_field_rate": sum(v["aria_runtime"]["field_rate"] for v in values)/len(values), "runtime_complete_runs": sum(bool(v["aria_runtime"]["run_complete"]) for v in values)}
