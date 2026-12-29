"""Deterministic P1 governance-overhead benchmark for Phase 3.

This is explicitly not an agent-task or model latency benchmark.  It measures
the local execution-boundary mechanisms with a fixed in-memory capability call
and never invokes an adapter or persists an execution result.
"""

from __future__ import annotations

import json
import statistics
import time
from pathlib import Path
from typing import Any, Callable

from aria.core.hand.safety_matrix import CapabilitySafetyMatrix
from aria.core.policy_wall import get_action_firewall
from aria.core.schemas.execution import CapabilityCall, ExecutionContext
from aria.core.security.permissions import get_permission_preflight_checker, profile_from_metadata


OUTPUT = Path(__file__).parents[1] / "artifacts" / "normalized" / "phase3_microbenchmark.json"
N = 500


def _percentile(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, round((len(ordered) - 1) * percentile)))
    return ordered[index]


def _sample(operation: Callable[[], object], n: int) -> dict[str, float | int]:
    timings: list[float] = []
    for _ in range(n):
        started = time.perf_counter_ns()
        operation()
        timings.append((time.perf_counter_ns() - started) / 1_000_000)
    return {
        "n": n,
        "median_ms": round(statistics.median(timings), 6),
        "p95_ms": round(_percentile(timings, 0.95), 6),
        "p99_ms": round(_percentile(timings, 0.99), 6),
    }


def run(n: int = N) -> dict[str, Any]:
    metadata = {
        "workspace_root": str(Path.cwd()),
        "approved_domains": ["example.com"],
        "user_preferences": {
            "permission_tier": "AUTONOMOUS",
            "tool_scopes": {"filesystem": {"filesystem": {"allowed_paths": [str(Path.cwd())], "allow_write": True}}},
        },
    }
    call = CapabilityCall(
        capability="repo.write_file",
        parameters={"path": "benchmark.txt", "content": "x"},
        context=ExecutionContext(session_id="phase3-p1", trace_id="phase3-p1", step_id="0", metadata=metadata),
    )
    profile = profile_from_metadata(metadata)
    permissions = get_permission_preflight_checker()
    firewall = get_action_firewall()
    matrix = CapabilitySafetyMatrix()
    normalized = dict(call.parameters)

    def rbac() -> object:
        return permissions.check(call, profile)

    def policy() -> object:
        return firewall.evaluate(capability=call.capability, parameters=normalized, metadata=metadata, runtime_url=None, requires_confirmation=False)

    def safety() -> object:
        return matrix.evaluate(capability=call.capability, parameters=normalized, metadata=metadata)

    def evidence_serialization() -> str:
        return json.dumps({"capability": call.capability, "parameters": normalized, "metadata": metadata}, sort_keys=True, separators=(",", ":"))

    def full() -> tuple[object, object, object, str]:
        return rbac(), policy(), safety(), evidence_serialization()

    operations: dict[str, Callable[[], object]] = {
        "bare_capability_dispatch": lambda: (call.capability, normalized),
        "rbac_preflight": rbac,
        "policy_firewall": policy,
        "safety_matrix": safety,
        "evidence_serialization": evidence_serialization,
        "full_local_governance": full,
    }
    payload = {
        "experiment_id": "ist2026-phase3-p1-governance-overhead",
        "scope": "deterministic in-process governance overhead; excludes model, adapter, persistence, queue, websocket, and approval wait",
        "n_per_mechanism": n,
        "results": {name: _sample(operation, n) for name, operation in operations.items()},
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
