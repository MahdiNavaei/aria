#!/usr/bin/env python3
"""Produce deterministic Phase-01 boot proofs (hook order + dependency readiness order)."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient


def _stable_hash(payload: Any) -> str:  # noqa: ANN401
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    rank = (len(values) - 1) * pct
    lo = int(rank)
    hi = min(lo + 1, len(values) - 1)
    fraction = rank - lo
    return values[lo] + ((values[hi] - values[lo]) * fraction)


def _dependency_readiness_definitions() -> list[dict[str, str]]:
    return [
        {
            "milestone": "redis.connected",
            "readiness_definition": "state store instance acquired and backend resolved",
            "proof_operation": "get_state_store() succeeded",
        },
        {
            "milestone": "redis.ready_write",
            "readiness_definition": "backend can persist and restore a probe payload",
            "proof_operation": "cache_set -> cache_get -> cache_delete roundtrip with run_id match",
        },
        {
            "milestone": "kafka.connected",
            "readiness_definition": "event bus adapter resolved and subscription API available",
            "proof_operation": "get_event_bus() succeeded and backend metadata captured",
        },
        {
            "milestone": "kafka.consumer.ready",
            "readiness_definition": "consumer path receives a probe event after subscription",
            "proof_operation": "subscribe handler observed probe_run_id within bounded wait",
        },
        {
            "milestone": "kafka.producer.ready",
            "readiness_definition": "producer path accepted publish and roundtrip completed",
            "proof_operation": "publish() returned and paired probe consumption completed",
        },
        {
            "milestone": "mcp.registry.loaded",
            "readiness_definition": "MCP client health snapshot available",
            "proof_operation": "get_mcp_client().get_health_snapshot() returned typed payload",
        },
        {
            "milestone": "mcp.sandbox.ready",
            "readiness_definition": "sandbox enforcement probe passed; optional noop MCP tool probe when session exists",
            "proof_operation": "run_sandbox_enforcement_probe() pass + noop tool call probe not failed",
        },
    ]


def _build_variance_watch(
    *,
    ready_ms: list[float],
    p50_ms: float,
    p95_ms: float,
    ratio_threshold: float,
    spread_threshold_ms: float,
) -> dict[str, Any]:
    minimum = min(ready_ms) if ready_ms else 0.0
    maximum = max(ready_ms) if ready_ms else 0.0
    spread = max(0.0, maximum - minimum)
    ratio = (p95_ms / p50_ms) if p50_ms > 0 else 0.0
    triggered_rules: list[str] = []
    if ratio_threshold > 0 and ratio > ratio_threshold:
        triggered_rules.append("p95_to_p50_ratio")
    if spread_threshold_ms > 0 and spread > spread_threshold_ms:
        triggered_rules.append("spread_ms")
    status = "watch" if triggered_rules else "ok"
    return {
        "status": status,
        "triggered_rules": triggered_rules,
        "p50_ms": round(p50_ms, 3),
        "p95_ms": round(p95_ms, 3),
        "p95_to_p50_ratio": round(ratio, 3),
        "min_ms": round(minimum, 3),
        "max_ms": round(maximum, 3),
        "spread_ms": round(spread, 3),
        "ratio_threshold": round(ratio_threshold, 3),
        "spread_threshold_ms": round(spread_threshold_ms, 3),
        "note": "Watch metric is advisory for ops; determinism gate is hash order stability.",
    }


async def _probe_dependency_readiness(run_id: int, mark: Any) -> dict[str, Any]:  # noqa: ANN401
    """Probe dependency-level readiness in a deterministic and local-safe manner."""
    from aria.adapters.redis.state_store import InMemoryStateStore, StateStore, get_state_store  # noqa: PLC0415
    from aria.config import get_settings  # noqa: PLC0415
    from aria.core.learning_artifacts.sandbox_probe import run_sandbox_enforcement_probe  # noqa: PLC0415
    from aria.core.mcp.client import get_mcp_client  # noqa: PLC0415
    from aria.events.bus import close_event_bus, get_event_bus  # noqa: PLC0415
    from aria.models.events import EventEnvelope, EventType  # noqa: PLC0415

    readiness: dict[str, Any] = {"proofs": {}}

    # Redis readiness (connected + write/read roundtrip)
    store = await get_state_store()
    redis_backend = "redis" if isinstance(store, StateStore) and not isinstance(store, InMemoryStateStore) else "inmemory"
    mark("redis.connected", backend=redis_backend)
    readiness["proofs"]["redis.connected"] = {
        "backend": redis_backend,
        "operation": "get_state_store",
        "pass": True,
    }
    probe_key = f"phase01:boot_probe:{run_id}"
    probe_payload = {"probe": "boot_dependency_readiness", "run_id": run_id}
    await store.cache_set(probe_key, probe_payload, ttl=30)
    restored = await store.cache_get(probe_key)
    await store.cache_delete(probe_key)
    if not isinstance(restored, dict) or int(restored.get("run_id", -1)) != run_id:
        msg = f"redis.ready_write probe failed for run {run_id}"
        raise RuntimeError(msg)
    mark("redis.ready_write", backend=redis_backend)
    readiness["redis_backend"] = redis_backend
    readiness["redis_ready_write"] = True
    readiness["proofs"]["redis.ready_write"] = {
        "operation": "cache_set/cache_get/cache_delete",
        "probe_key": probe_key,
        "pass": True,
    }

    # Kafka-equivalent event fabric readiness (connect + consume + publish)
    settings = get_settings()
    configured_backend = str(settings.event_bus.backend or "unknown").strip().lower()
    bus = await get_event_bus()
    equivalent_mode = configured_backend != "kafka"
    mark(
        "kafka.connected",
        configured_backend=configured_backend,
        adapter=bus.__class__.__name__,
        equivalent=equivalent_mode,
    )
    readiness["proofs"]["kafka.connected"] = {
        "configured_backend": configured_backend,
        "adapter": bus.__class__.__name__,
        "equivalent_mode": equivalent_mode,
        "operation": "get_event_bus",
        "pass": True,
    }

    consumed = asyncio.Event()
    consumed_probe_payload: dict[str, Any] = {}

    async def _handler(event: Any) -> None:  # noqa: ANN401
        if str(getattr(getattr(event, "event_type", None), "value", "")) != EventType.AGENT_COMMAND.value:
            return
        payload = getattr(event, "payload", {}) or {}
        if str(payload.get("probe_run_id") or "") == str(run_id):
            consumed_probe_payload.update(
                {
                    "event_type": str(getattr(getattr(event, "event_type", None), "value", "")),
                    "probe_run_id": str(payload.get("probe_run_id") or ""),
                },
            )
            consumed.set()

    await bus.subscribe([EventType.AGENT_COMMAND.value], _handler, group_id=f"phase01_boot_probe_{run_id}")
    publish_started = time.perf_counter()
    probe_event = EventEnvelope(
        event_type=EventType.AGENT_COMMAND,
        session_id=f"phase01-boot-{run_id}",
        trace_id=f"phase01-boot-{run_id}",
        payload={"probe": "event_fabric_readiness", "probe_run_id": str(run_id)},
    )
    await bus.publish(probe_event)
    publish_elapsed_ms = (time.perf_counter() - publish_started) * 1000.0
    await asyncio.wait_for(consumed.wait(), timeout=2.0)
    roundtrip_ms = (time.perf_counter() - publish_started) * 1000.0
    mark(
        "kafka.consumer.ready",
        configured_backend=configured_backend,
        equivalent=equivalent_mode,
        proof="probe_event_consumed",
        roundtrip_ms=round(roundtrip_ms, 3),
    )
    mark(
        "kafka.producer.ready",
        configured_backend=configured_backend,
        equivalent=equivalent_mode,
        proof="publish_ack_and_roundtrip",
        publish_elapsed_ms=round(publish_elapsed_ms, 3),
        roundtrip_ms=round(roundtrip_ms, 3),
    )
    readiness["kafka_configured_backend"] = configured_backend
    readiness["kafka_equivalent_mode"] = equivalent_mode
    readiness["kafka_consumer_ready"] = True
    readiness["kafka_producer_ready"] = True
    readiness["proofs"]["kafka.consumer.ready"] = {
        "operation": "subscribe + consume probe event",
        "probe_payload": consumed_probe_payload,
        "roundtrip_ms": round(roundtrip_ms, 3),
        "pass": True,
    }
    readiness["proofs"]["kafka.producer.ready"] = {
        "operation": "publish probe event",
        "publish_elapsed_ms": round(publish_elapsed_ms, 3),
        "roundtrip_ms": round(roundtrip_ms, 3),
        "pass": True,
    }
    await close_event_bus()

    # MCP equivalents: registry loaded + sandbox readiness
    mcp_client = get_mcp_client()
    mcp_snapshot = mcp_client.get_health_snapshot()
    mark(
        "mcp.registry.loaded",
        status=str(mcp_snapshot.get("status") or "unknown"),
        configured_endpoint=str(mcp_snapshot.get("configured_endpoint") or ""),
    )
    readiness["proofs"]["mcp.registry.loaded"] = {
        "operation": "get_health_snapshot",
        "status": str(mcp_snapshot.get("status") or "unknown"),
        "pass": True,
    }

    async def _probe_mcp_noop_tool_call() -> dict[str, Any]:
        sessions = getattr(mcp_client, "sessions", {}) or {}
        available_tools = list(mcp_client.get_available_tools())
        if not sessions:
            return {
                "attempted": False,
                "status": "skipped_no_connected_session",
                "available_tool_count": len(available_tools),
            }
        candidates = [
            name for name in available_tools
            if name.endswith(".noop") or name.endswith(".health") or name.endswith(".ping")
        ]
        if not candidates:
            return {
                "attempted": False,
                "status": "skipped_no_noop_capable_tool",
                "available_tool_count": len(available_tools),
            }
        tool_name = candidates[0]
        try:
            await mcp_client.call_tool(
                tool_name,
                {"probe": "boot_readiness_noop", "run_id": f"phase01-boot-{run_id}"},
            )
        except Exception as exc:  # pragma: no cover - depends on optional MCP runtime
            return {
                "attempted": True,
                "status": "failed",
                "tool_name": tool_name,
                "error": str(exc),
            }
        return {
            "attempted": True,
            "status": "passed",
            "tool_name": tool_name,
        }

    noop_probe = await _probe_mcp_noop_tool_call()
    probe = run_sandbox_enforcement_probe(environment=settings.env)
    if str(noop_probe.get("status") or "").strip().lower() == "failed":
        msg = f"mcp noop readiness probe failed for run {run_id}: {noop_probe.get('error')}"
        raise RuntimeError(msg)
    mark(
        "mcp.sandbox.ready",
        probe_passed=bool(probe.passed),
        reason_code=str(probe.reason_code),
        noop_status=str(noop_probe.get("status") or "unknown"),
        noop_attempted=bool(noop_probe.get("attempted")),
        noop_tool=str(noop_probe.get("tool_name") or ""),
    )
    readiness["mcp_status"] = str(mcp_snapshot.get("status") or "unknown")
    readiness["mcp_sandbox_ready"] = bool(probe.passed)
    readiness["mcp_sandbox_reason"] = str(probe.reason_code)
    readiness["mcp_noop_probe"] = noop_probe
    readiness["proofs"]["mcp.sandbox.ready"] = {
        "operation": "sandbox_enforcement_probe + optional noop tool call",
        "sandbox_probe_passed": bool(probe.passed),
        "sandbox_probe_reason": str(probe.reason_code),
        "noop_probe": noop_probe,
        "pass": bool(probe.passed) and str(noop_probe.get("status") or "").strip().lower() != "failed",
    }
    return readiness


def _run_once(run_id: int) -> dict[str, Any]:
    os.environ["ARIA_EVENT_BUS_BACKEND"] = "inmemory"
    os.environ["ARIA_RUN_E2E"] = "0"
    os.environ["WS_PING_INTERVAL"] = "1"

    from aria.api import main as api_main  # noqa: PLC0415

    api_main = importlib.reload(api_main)
    marks: list[dict[str, Any]] = []
    started = time.perf_counter()

    def _mark(name: str, **extra: Any) -> None:  # noqa: ANN401
        marks.append(
            {
                "name": str(name),
                "offset_ms": round((time.perf_counter() - started) * 1000.0, 3),
                **{k: v for k, v in extra.items() if v is not None},
            },
        )

    def _startup_checks() -> None:
        _mark("startup.hardening.checks.completed")

    def _start_worker(*_args: Any, **_kwargs: Any) -> None:
        _mark("hitl.timeout.worker.start.requested")
        return None

    def _stop_worker() -> None:
        _mark("hitl.timeout.worker.stop.requested")

    with (
        patch.object(api_main, "_run_phase6_1_startup_hardening_checks", _startup_checks),
        patch.object(api_main, "start_hitl_timeout_worker", _start_worker),
        patch.object(api_main, "stop_hitl_timeout_worker", _stop_worker),
    ):
        _mark("testclient.start")
        with TestClient(api_main.app) as client:
            _mark("lifespan.entered")
            health = client.get("/health")
            _mark("health.checked", status_code=int(health.status_code))
            if health.status_code != 200:
                msg = f"health endpoint failed during boot probe run {run_id}: {health.status_code}"
                raise RuntimeError(msg)
            readiness = asyncio.run(_probe_dependency_readiness(run_id, _mark))
            _mark("api.ready")
        _mark("lifespan.exited")

    hook_order = [
        item["name"]
        for item in marks
        if not (
            item["name"].startswith("redis.")
            or item["name"].startswith("kafka.")
            or item["name"].startswith("mcp.")
        )
    ]
    dependency_order = [
        item["name"]
        for item in marks
        if (
            item["name"].startswith("redis.")
            or item["name"].startswith("kafka.")
            or item["name"].startswith("mcp.")
        )
    ]
    return {
        "run_id": run_id,
        "milestones": marks,
        "hook_order": hook_order,
        "hook_order_hash": _stable_hash(hook_order),
        "dependency_order": dependency_order,
        "dependency_order_hash": _stable_hash(dependency_order),
        "dependency_readiness": readiness,
        "boot_ready_ms": next(
            (float(item["offset_ms"]) for item in marks if item.get("name") == "api.ready"),
            0.0,
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run deterministic boot hash probes for Phase 01.")
    parser.add_argument(
        "--runs",
        type=int,
        default=5,
        help="Number of restart-equivalent startup probes to run (default: 5).",
    )
    parser.add_argument(
        "--out-dir",
        default="Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot",
        help="Output directory for boot probe artifacts.",
    )
    parser.add_argument(
        "--fingerprints-dir",
        default="Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints",
        help="Output directory for boot hash fingerprint summary.",
    )
    parser.add_argument(
        "--variance-ratio-threshold",
        type=float,
        default=10.0,
        help="Advisory watch threshold for (boot_ready_p95_ms / boot_ready_p50_ms).",
    )
    parser.add_argument(
        "--variance-spread-ms-threshold",
        type=float,
        default=500.0,
        help="Advisory watch threshold for max(boot_ready_ms)-min(boot_ready_ms).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fingerprints_dir = Path(args.fingerprints_dir)
    fingerprints_dir.mkdir(parents=True, exist_ok=True)
    runs = max(1, int(args.runs))

    rows = [_run_once(index + 1) for index in range(runs)]
    for row in rows:
        _write_json(out_dir / f"boot_run_{row['run_id']}.json", row)

    hook_hashes = [str(row["hook_order_hash"]) for row in rows]
    dependency_hashes = [str(row["dependency_order_hash"]) for row in rows]
    ready_ms = sorted(float(row["boot_ready_ms"]) for row in rows)
    hook_hash_consistent = len(set(hook_hashes)) == 1
    dependency_hash_consistent = len(set(dependency_hashes)) == 1
    p50 = statistics.median(ready_ms)
    p95 = _percentile(ready_ms, 0.95)
    variance_watch = _build_variance_watch(
        ready_ms=ready_ms,
        p50_ms=p50,
        p95_ms=p95,
        ratio_threshold=max(float(args.variance_ratio_threshold), 0.0),
        spread_threshold_ms=max(float(args.variance_spread_ms_threshold), 0.0),
    )
    definitions = _dependency_readiness_definitions()

    summary = {
        "runs": runs,
        "hook_hash_consistent": hook_hash_consistent,
        "dependency_hash_consistent": dependency_hash_consistent,
        "hook_order_hashes": hook_hashes,
        "dependency_order_hashes": dependency_hashes,
        "canonical_hook_order": rows[0]["hook_order"] if rows else [],
        "canonical_dependency_order": rows[0]["dependency_order"] if rows else [],
        "boot_ready_ms": ready_ms,
        "boot_ready_p50_ms": round(p50, 3),
        "boot_ready_p95_ms": round(p95, 3),
        "boot_readiness_variance_watch": variance_watch,
        "dependency_readiness_definitions": definitions,
    }
    summary["overall_pass"] = hook_hash_consistent and dependency_hash_consistent
    _write_json(out_dir / "boot_hash_summary.json", summary)

    _write_json(
        fingerprints_dir / "boot_order_hashes.json",
        {
            "runs": runs,
            "overall_pass": summary["overall_pass"],
            "hook_hash_consistent": hook_hash_consistent,
            "dependency_hash_consistent": dependency_hash_consistent,
            "hook_order_hashes": hook_hashes,
            "dependency_order_hashes": dependency_hashes,
            "canonical_hook_order": summary["canonical_hook_order"],
            "canonical_dependency_order": summary["canonical_dependency_order"],
            "boot_readiness_variance_watch": variance_watch,
            "dependency_readiness_definitions": definitions,
        },
    )
    return 0 if summary["overall_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
