#!/usr/bin/env python3
"""Phase-05 load generator with real timing capture for mixed workloads."""

from __future__ import annotations

import argparse
import asyncio
import copy
import csv
import json
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from metrics_collector import MetricsCollector, percentile  # noqa: E402

from aria.adapters.redis.state_store import StateStore
from aria.core.brain.graph import Brain
from aria.core.brain.nodes.hitl import HITLNode, submit_hitl_response
from aria.core.brain.state import HITLRequest, TaskStatus, create_initial_state

import aria.adapters.redis.state_store as state_store_module
import aria.adapters.redis as redis_adapter_module
import aria.core.llm as llm_module
import aria.core.memory as memory_module
import aria.core.resilience.preflight as preflight_module
import aria.core.brain.nodes.hitl as hitl_node_module
import aria.utils.events as events_module


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def as_status(value: Any) -> str:  # noqa: ANN401
    if hasattr(value, "value"):
        return str(value.value)
    return str(value)


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def stable_hash(payload: Any) -> str:  # noqa: ANN401
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    import hashlib

    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def linear_slope(points: list[tuple[float, float]]) -> float:
    if len(points) < 2:
        return 0.0
    n = float(len(points))
    sx = sum(p[0] for p in points)
    sy = sum(p[1] for p in points)
    sxy = sum(p[0] * p[1] for p in points)
    sx2 = sum(p[0] * p[0] for p in points)
    denom = (n * sx2) - (sx * sx)
    if denom == 0:
        return 0.0
    return ((n * sxy) - (sx * sy)) / denom


def event_type_name(raw: Any) -> str:  # noqa: ANN401
    if hasattr(raw, "value"):
        return str(raw.value)
    raw_str = str(raw)
    if "." in raw_str:
        tail = raw_str.split(".")[-1]
        return tail.lower().replace("_", ".")
    return raw_str


class FakeStateStore(StateStore):
    """StateStore-compatible in-memory backend for deterministic benchmarking."""

    def __init__(self) -> None:
        super().__init__()
        self._mem_lock = asyncio.Lock()
        self._mem_sessions: dict[str, dict[str, Any]] = {}
        self._mem_pending: set[str] = set()

    async def connect(self) -> None:
        return

    async def disconnect(self) -> None:
        return

    async def set_session_state(self, session_id: str, state: dict[str, Any]) -> None:
        async with self._mem_lock:
            self._mem_sessions[session_id] = copy.deepcopy(state)

    async def get_session_state(self, session_id: str) -> dict[str, Any] | None:
        async with self._mem_lock:
            payload = self._mem_sessions.get(session_id)
            return copy.deepcopy(payload) if payload is not None else None

    async def hitl_pending_add(self, session_id: str, expires_at: float | None = None) -> None:
        _ = expires_at
        async with self._mem_lock:
            self._mem_pending.add(session_id)

    async def hitl_pending_remove(self, session_id: str) -> None:
        async with self._mem_lock:
            self._mem_pending.discard(session_id)

    async def hitl_expire_if_pending(
        self,
        session_id: str,
        expired_at: float,
        *,
        transition_id: str | None = None,
    ) -> dict[str, Any]:
        _ = transition_id
        key = f"hitl:{session_id}"
        async with self._mem_lock:
            current = self._mem_sessions.get(key)
            if not isinstance(current, dict):
                return {"changed": False, "reason": "missing"}
            if str(current.get("status") or "").strip().lower() != "pending":
                return {"changed": False, "reason": "already_resolved"}
            next_state = copy.deepcopy(current)
            next_state["status"] = "expired"
            next_state["decision_state"] = "expired"
            next_state["expired_at"] = expired_at
            self._mem_sessions[key] = next_state
            self._mem_pending.discard(session_id)
            return {"changed": True, "state": copy.deepcopy(next_state)}

    async def hitl_respond_if_waiting(
        self,
        session_id: str,
        request_id: str,
        response: dict[str, Any],
        *,
        responded_at: str,
        transition_id: str | None = None,
        fencing_token: int | None = None,
    ) -> dict[str, Any]:
        _ = transition_id
        _ = fencing_token
        key = f"hitl:{session_id}"
        async with self._mem_lock:
            current = self._mem_sessions.get(key)
            if not isinstance(current, dict):
                return {"changed": False, "reason": "missing"}
            if str(current.get("status") or "").strip().lower() != "pending":
                return {"changed": False, "reason": "already_resolved"}
            expected_request = ""
            req_payload = current.get("request")
            if isinstance(req_payload, dict):
                expected_request = str(req_payload.get("request_id") or "").strip()
            incoming = str(request_id or "").strip()
            if expected_request and incoming and expected_request != incoming:
                return {"changed": False, "reason": "request_id_mismatch"}
            next_state = copy.deepcopy(current)
            next_state["status"] = "responded"
            action = str(response.get("action") or "").strip().lower()
            if action in {"approve", "correct", "completed"}:
                next_state["decision_state"] = "approved"
            elif action == "reject":
                next_state["decision_state"] = "rejected"
            else:
                next_state["decision_state"] = str(next_state.get("decision_state") or "waiting")
            next_state["response"] = copy.deepcopy(response)
            next_state["responded_at"] = responded_at
            self._mem_sessions[key] = next_state
            self._mem_pending.discard(session_id)
            return {"changed": True, "state": copy.deepcopy(next_state)}


class FakeMemoryManager:
    def __init__(self, **kwargs: Any) -> None:  # noqa: ANN401
        self.kwargs = kwargs

    async def clear_run_memory(self) -> None:
        return


class FakeLLMResponse:
    def __init__(self, content: str) -> None:
        self.content = content


class FakeLLMClient:
    def __init__(
        self,
        *,
        rng: random.Random,
        llm_trace: list[dict[str, Any]],
        trace_lock: asyncio.Lock,
        timeout_rate: float,
        spike_rate: float,
    ) -> None:
        self.rng = rng
        self.llm_trace = llm_trace
        self.trace_lock = trace_lock
        self.timeout_rate = max(0.0, min(1.0, timeout_rate))
        self.spike_rate = max(0.0, min(1.0, spike_rate))

    async def generate(self, **kwargs: Any) -> FakeLLMResponse:  # noqa: ANN401
        _ = kwargs
        start = time.perf_counter()
        error_code = ""
        base_delay = self.rng.uniform(0.08, 0.22)
        if self.rng.random() < self.spike_rate:
            base_delay += self.rng.uniform(0.35, 0.95)
        await asyncio.sleep(base_delay)
        if self.rng.random() < self.timeout_rate:
            error_code = "llm_timeout"
            latency_ms = (time.perf_counter() - start) * 1000.0
            async with self.trace_lock:
                self.llm_trace.append(
                    {
                        "ts": now_iso(),
                        "latency_ms": latency_ms,
                        "success": False,
                        "error": error_code,
                    },
                )
            raise RuntimeError(error_code)
        latency_ms = (time.perf_counter() - start) * 1000.0
        async with self.trace_lock:
            self.llm_trace.append(
                {
                    "ts": now_iso(),
                    "latency_ms": latency_ms,
                    "success": True,
                    "error": "",
                },
            )
        return FakeLLMResponse("qa-phase5-response")


@dataclass(slots=True)
class RequestRecord:
    request_id: str
    run_id: str
    flow_type: str
    success: bool
    status: str
    error_code: str
    start_ts: str
    end_ts: str
    latency_ms: float


class RuntimeHarness:
    def __init__(self, *, rng: random.Random, timeout_rate: float, spike_rate: float) -> None:
        self.rng = rng
        self.timeout_rate = timeout_rate
        self.spike_rate = spike_rate
        self.store = FakeStateStore()
        self.llm_trace: list[dict[str, Any]] = []
        self.llm_lock = asyncio.Lock()
        self.ws_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self.ws_trace: list[dict[str, Any]] = []
        self.ws_stop = asyncio.Event()
        self.ws_task: asyncio.Task[None] | None = None
        self.server_events: list[dict[str, Any]] = []
        self.patches: dict[str, Any] = {}

    async def __aenter__(self) -> "RuntimeHarness":
        self.patches["preflight"] = preflight_module.ensure_infrastructure_ready
        self.patches["state_store_get"] = state_store_module.get_state_store
        self.patches["redis_adapter_get"] = redis_adapter_module.get_state_store
        self.patches["hitl_get"] = hitl_node_module.get_state_store
        self.patches["llm_get"] = llm_module.get_llm_client
        self.patches["memory_manager"] = memory_module.MemoryManager
        self.patches["emit"] = events_module.EventEmitter.emit

        async def fake_preflight() -> dict[str, Any]:
            return {"ok": True}

        async def fake_get_store() -> FakeStateStore:
            return self.store

        fake_llm = FakeLLMClient(
            rng=self.rng,
            llm_trace=self.llm_trace,
            trace_lock=self.llm_lock,
            timeout_rate=self.timeout_rate,
            spike_rate=self.spike_rate,
        )

        async def fake_emit(cls, event_type: Any, payload: dict[str, Any], metadata: dict[str, Any] | None = None) -> str:
            emit_ns = time.perf_counter_ns()
            ctx = events_module.EventEmitter.get_context()
            run_id = str((metadata or {}).get("run_id") or payload.get("run_id") or ctx.get("session_id") or "")
            event_name = event_type_name(event_type)
            row = {
                "ts": now_iso(),
                "emit_ns": emit_ns,
                "event_type": event_name,
                "run_id": run_id,
                "payload": dict(payload or {}),
                "metadata": dict(metadata or {}),
            }
            self.server_events.append(row)
            await self.ws_queue.put(row)
            return f"evt-{uuid4().hex}"

        preflight_module.ensure_infrastructure_ready = fake_preflight
        state_store_module.get_state_store = fake_get_store
        redis_adapter_module.get_state_store = fake_get_store
        hitl_node_module.get_state_store = fake_get_store
        llm_module.get_llm_client = lambda: fake_llm
        memory_module.MemoryManager = FakeMemoryManager
        events_module.EventEmitter.emit = classmethod(fake_emit)
        self.ws_task = asyncio.create_task(self.ws_probe_loop())
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:  # noqa: ANN401
        self.ws_stop.set()
        if self.ws_task is not None:
            await self.ws_task
        preflight_module.ensure_infrastructure_ready = self.patches["preflight"]
        state_store_module.get_state_store = self.patches["state_store_get"]
        redis_adapter_module.get_state_store = self.patches["redis_adapter_get"]
        hitl_node_module.get_state_store = self.patches["hitl_get"]
        llm_module.get_llm_client = self.patches["llm_get"]
        memory_module.MemoryManager = self.patches["memory_manager"]
        events_module.EventEmitter.emit = self.patches["emit"]

    async def ws_probe_loop(self) -> None:
        while not self.ws_stop.is_set() or not self.ws_queue.empty():
            try:
                item = await asyncio.wait_for(self.ws_queue.get(), timeout=0.2)
            except TimeoutError:
                continue
            recv_ns = time.perf_counter_ns()
            latency_ms = (recv_ns - int(item["emit_ns"])) / 1_000_000.0
            self.ws_trace.append(
                {
                    "ts": now_iso(),
                    "run_id": str(item.get("run_id") or ""),
                    "event_type": str(item.get("event_type") or ""),
                    "emit_ns": int(item["emit_ns"]),
                    "recv_ns": recv_ns,
                    "latency_ms": latency_ms,
                },
            )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase-05 load generator")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--out-root", required=True, help="Output root for this run tier")
    parser.add_argument("--label", required=True, help="Run label")
    parser.add_argument("--mode", choices=["load", "soak"], default="load", help="Run mode")
    parser.add_argument("--concurrency", type=int, default=10, help="Concurrent workers")
    parser.add_argument("--total-requests", type=int, default=100, help="Total requests for load mode")
    parser.add_argument("--duration-seconds", type=int, default=1200, help="Duration for soak mode")
    parser.add_argument("--respond-ratio", type=float, default=0.8, help="Respond-only ratio")
    parser.add_argument("--warmup", type=int, default=5, help="Warmup request count")
    parser.add_argument("--seed", type=int, default=5050, help="Deterministic seed")
    parser.add_argument("--metrics-interval", type=float, default=0.5, help="Metrics sampling interval")
    parser.add_argument("--llm-timeout-rate", type=float, default=0.01, help="Synthetic LLM timeout probability")
    parser.add_argument("--llm-spike-rate", type=float, default=0.05, help="Synthetic LLM spike probability")
    return parser.parse_args()


async def run_respond_only(*, harness: RuntimeHarness, run_id: str) -> RequestRecord:
    request_id = f"req-{uuid4().hex}"
    start = time.perf_counter()
    start_ts = now_iso()
    success = True
    status = "completed"
    error_code = ""
    try:
        brain = Brain()
        state = await brain.run(
            goal="سلام. لطفا کوتاه پاسخ بده.",
            domain="generic",
            session_id=run_id,
            user_id="phase5",
            automation_mode=False,
        )
        status = as_status(state.get("task_status"))
        success = status == TaskStatus.COMPLETED.value
        error_code = str(state.get("error_code") or "")
    except Exception as exc:  # noqa: BLE001
        success = False
        status = "failed"
        error_code = str(exc)
    end_ts = now_iso()
    latency_ms = (time.perf_counter() - start) * 1000.0
    return RequestRecord(
        request_id=request_id,
        run_id=run_id,
        flow_type="respond_only",
        success=success,
        status=status,
        error_code=error_code,
        start_ts=start_ts,
        end_ts=end_ts,
        latency_ms=latency_ms,
    )


async def run_hitl_resume(*, harness: RuntimeHarness, run_id: str) -> RequestRecord:
    request_id = f"req-{uuid4().hex}"
    start = time.perf_counter()
    start_ts = now_iso()
    success = True
    status = "executing"
    error_code = ""
    try:
        state = create_initial_state(
            session_id=run_id,
            user_id="phase5",
            goal="need approval",
            domain="generic",
            automation_mode=False,
        )
        state["task_status"] = TaskStatus.WAITING_HUMAN
        hitl_request = HITLRequest(
            request_id=request_id,
            reason="performance_probe",
            context={"source": "phase5", "flow": "hitl_resume"},
            options=["approve", "reject"],
            timeout_seconds=3,
        )
        state["hitl_request"] = hitl_request
        node = HITLNode(poll_interval=0.01)

        async def submit_response() -> None:
            await asyncio.sleep(0.03)
            await submit_hitl_response(
                run_id,
                {
                    "request_id": request_id,
                    "action": "approve",
                    "reason": "phase5-auto-approve",
                },
            )

        responder = asyncio.create_task(submit_response())
        update = await node(state)
        await responder
        status = as_status(update.get("task_status") or "")
        success = status == TaskStatus.EXECUTING.value
        if not success:
            error_code = str(update.get("error") or update.get("error_code") or "hitl_resume_failed")
    except Exception as exc:  # noqa: BLE001
        success = False
        status = "failed"
        error_code = str(exc)
    end_ts = now_iso()
    latency_ms = (time.perf_counter() - start) * 1000.0
    return RequestRecord(
        request_id=request_id,
        run_id=run_id,
        flow_type="hitl_resume",
        success=success,
        status=status,
        error_code=error_code,
        start_ts=start_ts,
        end_ts=end_ts,
        latency_ms=latency_ms,
    )


def summarize_requests(records: list[RequestRecord]) -> dict[str, Any]:
    def bucket(flow: str) -> list[RequestRecord]:
        return [item for item in records if item.flow_type == flow]

    def stats_for(items: list[RequestRecord]) -> dict[str, Any]:
        latencies = [item.latency_ms for item in items]
        total = len(items)
        failed = len([item for item in items if not item.success])
        p95 = percentile(latencies, 95)
        p99 = percentile(latencies, 99)
        return {
            "count": total,
            "error_count": failed,
            "error_rate": 0.0 if total == 0 else float(failed) / float(total),
            "latency_ms": {
                "p50": percentile(latencies, 50),
                "p95": p95,
                "p99": p99,
                "max": 0.0 if not latencies else max(latencies),
                "p99_to_p95_ratio": 0.0 if p95 == 0 else p99 / p95,
            },
        }

    return {
        "overall": stats_for(records),
        "respond_only": stats_for(bucket("respond_only")),
        "hitl_resume": stats_for(bucket("hitl_resume")),
    }


def evaluate_budgets(
    *,
    mode: str,
    request_summary: dict[str, Any],
    ws_summary: dict[str, Any],
    collector_summary: dict[str, Any],
) -> tuple[dict[str, bool], dict[str, Any]]:
    ratio = float(request_summary["overall"]["latency_ms"]["p99_to_p95_ratio"])
    system_cpu_p95 = float(collector_summary.get("system_cpu_p95") or 0.0)
    cpu_over_80_ratio = float(collector_summary.get("sustained_cpu_over_80_ratio") or 0.0)
    memory_slope = float(collector_summary.get("rss_slope_bytes_per_sec") or 0.0)
    memory_delta = float(collector_summary.get("rss_delta_bytes") or 0.0)
    sample_duration = float(collector_summary.get("duration_seconds") or 0.0)

    # Memory flatness is evaluated differently for short bursts versus soak windows.
    # For sub-120s load runs, slope is noisy because of one-time allocator warmup,
    # so we enforce a bounded RSS delta instead. Soak keeps strict slope checks.
    if mode == "soak" or sample_duration >= 120.0:
        memory_flat = abs(memory_slope) <= 200_000.0
        memory_rule = "abs(rss_slope_bytes_per_sec) <= 200000"
    else:
        memory_flat = abs(memory_delta) <= 16 * 1024 * 1024
        memory_rule = "abs(rss_delta_bytes) <= 16777216"

    cpu_sustained = system_cpu_p95 < 80.0 and cpu_over_80_ratio <= 0.10

    budget_eval = {
        "respond_only_under_5s": request_summary["respond_only"]["latency_ms"]["p95"] < 5000.0,
        "hitl_resume_under_3s": request_summary["hitl_resume"]["latency_ms"]["p95"] < 3000.0,
        "ws_under_200ms": ws_summary["latency_ms"]["p95"] < 200.0,
        "tail_p99_lte_2x_p95": ratio <= 2.0,
        "cpu_under_80_sustained": cpu_sustained,
        "memory_slope_flat": memory_flat,
    }
    budget_details = {
        "cpu_rule": "system_cpu_p95 < 80 and sustained_cpu_over_80_ratio <= 0.10",
        "cpu_observed": {
            "system_cpu_p95": system_cpu_p95,
            "sustained_cpu_over_80_ratio": cpu_over_80_ratio,
        },
        "memory_rule": memory_rule,
        "memory_observed": {
            "rss_slope_bytes_per_sec": memory_slope,
            "rss_delta_bytes": memory_delta,
            "sample_duration_seconds": sample_duration,
        },
    }
    return budget_eval, budget_details


async def run_workload(args: argparse.Namespace) -> dict[str, Any]:
    repo_root = Path(args.repo_root).resolve()
    out_root = (repo_root / args.out_root).resolve()
    raw_dir = out_root / "raw"
    metrics_dir = out_root / "metrics"
    traces_dir = out_root / "traces"
    logs_dir = out_root / "logs"
    ws_dir = out_root / "ws"
    kafka_dir = out_root / "kafka"
    redis_dir = out_root / "redis"
    for path in [raw_dir, metrics_dir, traces_dir, logs_dir, ws_dir, kafka_dir, redis_dir]:
        ensure_dir(path)

    rng = random.Random(args.seed)
    requests: list[RequestRecord] = []
    failures: list[dict[str, Any]] = []

    collector = MetricsCollector(interval_seconds=args.metrics_interval)
    metrics_stop = asyncio.Event()

    async def sample_metrics() -> None:
        collector.capture_once()
        while not metrics_stop.is_set():
            await asyncio.sleep(args.metrics_interval)
            collector.capture_once()

    metrics_task = asyncio.create_task(sample_metrics())

    async with RuntimeHarness(
        rng=rng,
        timeout_rate=float(args.llm_timeout_rate),
        spike_rate=float(args.llm_spike_rate),
    ) as harness:
        warmup_count = max(0, int(args.warmup))
        for idx in range(warmup_count):
            _ = await run_respond_only(harness=harness, run_id=f"{args.label}-warmup-{idx:03d}")

        semaphore = asyncio.Semaphore(max(1, int(args.concurrency)))
        start_at = time.perf_counter()

        async def run_one(index: int, flow: str) -> RequestRecord:
            run_id = f"{args.label}-{flow}-{index:05d}"
            async with semaphore:
                if flow == "respond_only":
                    return await run_respond_only(harness=harness, run_id=run_id)
                return await run_hitl_resume(harness=harness, run_id=run_id)

        def consume_record(record: RequestRecord) -> None:
            requests.append(record)
            if not record.success:
                failures.append(
                    {
                        "request_id": record.request_id,
                        "run_id": record.run_id,
                        "flow_type": record.flow_type,
                        "error_code": record.error_code,
                    },
                )

        if args.mode == "load":
            flow_plan: list[str] = []
            total_requests = max(1, int(args.total_requests))
            for _ in range(total_requests):
                flow_plan.append("respond_only" if rng.random() < float(args.respond_ratio) else "hitl_resume")
            tasks: list[asyncio.Task[RequestRecord]] = [
                asyncio.create_task(run_one(idx, flow)) for idx, flow in enumerate(flow_plan, start=1)
            ]
            for task in asyncio.as_completed(tasks):
                consume_record(await task)
        else:
            duration = max(1, int(args.duration_seconds))
            active_tasks: set[asyncio.Task[RequestRecord]] = set()
            req_index = 0
            target_parallel = max(1, int(args.concurrency))
            while time.perf_counter() - start_at < float(duration):
                while len(active_tasks) < target_parallel and time.perf_counter() - start_at < float(duration):
                    req_index += 1
                    flow = "respond_only" if rng.random() < float(args.respond_ratio) else "hitl_resume"
                    active_tasks.add(asyncio.create_task(run_one(req_index, flow)))
                if not active_tasks:
                    await asyncio.sleep(0.005)
                    continue
                done, pending = await asyncio.wait(
                    active_tasks,
                    timeout=0.25,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                active_tasks = set(pending)
                for done_task in done:
                    consume_record(await done_task)

            if active_tasks:
                done, _ = await asyncio.wait(active_tasks)
                for done_task in done:
                    consume_record(await done_task)

        run_duration_seconds = time.perf_counter() - start_at
        metrics_stop.set()
        await metrics_task

        request_summary = summarize_requests(requests)
        ws_samples = list(harness.ws_trace)
        llm_trace = list(harness.llm_trace)
        server_events = list(harness.server_events)

    collector_summary = collector.summary()
    ws_latency = [float(item["latency_ms"]) for item in ws_samples]
    ws_summary = {
        "count": len(ws_latency),
        "latency_ms": {
            "p50": percentile(ws_latency, 50),
            "p95": percentile(ws_latency, 95),
            "p99": percentile(ws_latency, 99),
            "max": 0.0 if not ws_latency else max(ws_latency),
        },
    }
    llm_lat = [float(item["latency_ms"]) for item in llm_trace]
    llm_errors = [item for item in llm_trace if not bool(item.get("success"))]
    llm_summary = {
        "call_count": len(llm_trace),
        "error_count": len(llm_errors),
        "error_rate": 0.0 if not llm_trace else float(len(llm_errors)) / float(len(llm_trace)),
        "latency_ms": {
            "p50": percentile(llm_lat, 50),
            "p95": percentile(llm_lat, 95),
            "p99": percentile(llm_lat, 99),
            "max": 0.0 if not llm_lat else max(llm_lat),
        },
    }
    budget_eval, budget_details = evaluate_budgets(
        mode=str(args.mode),
        request_summary=request_summary,
        ws_summary=ws_summary,
        collector_summary=collector_summary,
    )

    # Write raw request CSV
    request_csv = raw_dir / "request_timings.csv"
    with request_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "request_id",
                "run_id",
                "flow_type",
                "success",
                "status",
                "error_code",
                "start_ts",
                "end_ts",
                "latency_ms",
            ],
        )
        for item in requests:
            writer.writerow(
                [
                    item.request_id,
                    item.run_id,
                    item.flow_type,
                    item.success,
                    item.status,
                    item.error_code,
                    item.start_ts,
                    item.end_ts,
                    f"{item.latency_ms:.6f}",
                ],
            )
    request_jsonl = raw_dir / "request_timings.jsonl"
    with request_jsonl.open("w", encoding="utf-8") as handle:
        for item in requests:
            handle.write(
                json.dumps(
                    {
                        "request_id": item.request_id,
                        "run_id": item.run_id,
                        "flow_type": item.flow_type,
                        "success": item.success,
                        "status": item.status,
                        "error_code": item.error_code,
                        "start_ts": item.start_ts,
                        "end_ts": item.end_ts,
                        "latency_ms": item.latency_ms,
                    },
                    ensure_ascii=False,
                )
                + "\n",
            )

    # Write WS trace and CSV
    ws_csv = ws_dir / "ws_latency_samples.csv"
    with ws_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["ts", "run_id", "event_type", "emit_ns", "recv_ns", "latency_ms"])
        for item in ws_samples:
            writer.writerow(
                [
                    item["ts"],
                    item["run_id"],
                    item["event_type"],
                    item["emit_ns"],
                    item["recv_ns"],
                    f"{float(item['latency_ms']):.6f}",
                ],
            )
    (ws_dir / "ws_trace.json").write_text(json.dumps(ws_samples, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    # LLM trace
    llm_csv = traces_dir / "llm_calls.csv"
    with llm_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["ts", "latency_ms", "success", "error"])
        for item in llm_trace:
            writer.writerow([item["ts"], f"{float(item['latency_ms']):.6f}", bool(item["success"]), item["error"]])
    (traces_dir / "llm_trace.json").write_text(json.dumps(llm_trace, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    # Server event trace
    (traces_dir / "server_events.json").write_text(
        json.dumps(server_events, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    collector.write_csv(metrics_dir / "resource_samples.csv")
    collector.write_summary_json(metrics_dir / "resource_summary.json")

    summary_payload = {
        "generated_at": now_iso(),
        "label": args.label,
        "mode": args.mode,
        "seed": args.seed,
        "concurrency": args.concurrency,
        "warmup_count": args.warmup,
        "run_duration_seconds": run_duration_seconds,
        "request_count": len(requests),
        "request_summary": request_summary,
        "ws_summary": ws_summary,
        "llm_summary": llm_summary,
        "resource_summary": collector_summary,
        "budget_eval": budget_eval,
        "budget_details": budget_details,
        "failure_count": len(failures),
        "failures": failures[:200],
    }
    summary_payload["suite_hash"] = stable_hash(
        {
            "label": args.label,
            "request_rows": [
                {
                    "run_id": item.run_id,
                    "flow_type": item.flow_type,
                    "success": item.success,
                    "latency_ms": round(item.latency_ms, 3),
                }
                for item in requests
            ],
        },
    )
    (metrics_dir / "summary.json").write_text(json.dumps(summary_payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    (metrics_dir / "budget_eval.json").write_text(json.dumps(budget_eval, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    # Lightweight placeholders for kafka/redis traces in this harness run.
    kafka_payload = {
        "generated_at": now_iso(),
        "note": "No external Kafka dependency in this load generator run.",
        "events_seen": len([item for item in server_events if "kafka" in str(item.get("event_type") or "")]),
    }
    redis_payload = {
        "generated_at": now_iso(),
        "note": "State operations executed via FakeStateStore (StateStore subclass) for deterministic local benchmark.",
        "session_records_estimate": len([item for item in requests if item.flow_type == "hitl_resume"]),
    }
    (kafka_dir / "kafka_trace.json").write_text(json.dumps(kafka_payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    (redis_dir / "redis_trace.json").write_text(json.dumps(redis_payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    run_log = {
        "generated_at": now_iso(),
        "command": " ".join(sys.argv),
        "cwd": str(repo_root.as_posix()),
        "status": "ok",
    }
    (logs_dir / "run_log.json").write_text(json.dumps(run_log, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return summary_payload


def main() -> int:
    args = parse_args()
    summary = asyncio.run(run_workload(args))
    # Baseline strict gate: if concurrency 10 fails budget, return non-zero.
    if str(args.mode) == "load" and int(args.concurrency) == 10:
        passed = all(bool(value) for value in summary.get("budget_eval", {}).values())
        return 0 if passed else 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
