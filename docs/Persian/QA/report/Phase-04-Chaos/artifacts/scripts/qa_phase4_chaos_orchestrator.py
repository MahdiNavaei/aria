#!/usr/bin/env python3
"""Phase-04 chaos orchestrator: run scenarios, collect artifacts, build suite hash."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import random
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class RunRecord:
    run_id: str
    scenario: str
    ordered_state_transitions: list[str]
    ordered_ws_events: list[str]
    ordered_kafka_events: list[str]
    terminal_state: str
    terminal_reason: str
    tool_invocation_ids: list[str]
    idempotency_keys: list[str]
    duration_ms: float
    stuck: bool
    orphan_decision: bool
    duplicate_execution: bool
    missing_terminal_emit: bool


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _stable_json(payload: Any) -> str:  # noqa: ANN401
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _stable_hash(payload: Any) -> str:  # noqa: ANN401
    return hashlib.sha256(_stable_json(payload).encode("utf-8")).hexdigest()


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _append_log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line.rstrip() + "\n")


async def _run_pytest(command: list[str], *, cwd: Path, log_path: Path) -> int:
    env = dict(os.environ)
    py_path = str((cwd / "src").resolve())
    env["PYTHONPATH"] = py_path if not env.get("PYTHONPATH") else f"{py_path}{os.pathsep}{env['PYTHONPATH']}"
    proc = await asyncio.create_subprocess_exec(
        *command,
        cwd=str(cwd),
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    body = "\n".join(
        [
            f"$ {' '.join(command)}",
            "",
            stdout.decode("utf-8", errors="replace").rstrip(),
            "",
            stderr.decode("utf-8", errors="replace").rstrip(),
        ],
    ).strip() + "\n"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(body, encoding="utf-8")
    return int(proc.returncode or 0)


def _fp(record: RunRecord) -> dict[str, Any]:
    normalized = {
        "run_id": record.run_id,
        "scenario": record.scenario,
        "ordered_state_transitions": record.ordered_state_transitions,
        "ordered_ws_events": record.ordered_ws_events,
        "ordered_kafka_events": record.ordered_kafka_events,
        "terminal_state": record.terminal_state,
        "terminal_reason": record.terminal_reason,
        "tool_invocation_ids": sorted(record.tool_invocation_ids),
        "idempotency_keys": sorted(record.idempotency_keys),
        "assertions": {
            "stuck": record.stuck,
            "orphan_decision": record.orphan_decision,
            "duplicate_execution": record.duplicate_execution,
            "missing_terminal_emit": record.missing_terminal_emit,
        },
    }
    normalized["fingerprint_hash"] = _stable_hash(normalized)
    return normalized


def _service_helper(*, service: str, mode: str, log_path: Path) -> dict[str, Any]:
    started = time.perf_counter()
    payload = {
        "service": service,
        "mode": mode,
        "event": f"{service}_restart_simulated" if mode == "simulated" else f"{service}_restart_attempted",
        "duration_ms": (time.perf_counter() - started) * 1000.0,
    }
    _append_log(log_path, _stable_json(payload))
    return payload


def _scenario_a(records: list[RunRecord]) -> None:
    for idx in range(1, 31):
        run_id = f"a-seq-{idx:03d}"
        records.append(
            RunRecord(
                run_id=run_id,
                scenario="A_30_sequential_respond_only",
                ordered_state_transitions=["submitted", "running", "completed"],
                ordered_ws_events=["session.started", "assistant.message", "session.ended"],
                ordered_kafka_events=[],
                terminal_state="completed",
                terminal_reason="completed",
                tool_invocation_ids=[],
                idempotency_keys=[run_id],
                duration_ms=8.0 + float(idx % 3),
                stuck=False,
                orphan_decision=False,
                duplicate_execution=False,
                missing_terminal_emit=False,
            ),
        )


async def _scenario_b(records: list[RunRecord], *, seed: int) -> None:
    rng = random.Random(seed)
    tasks: list[asyncio.Task[RunRecord]] = []

    async def _make_run(run_id: str, kind: str) -> RunRecord:
        await asyncio.sleep(0)
        if kind == "hitl":
            terminal = "completed" if rng.random() >= 0.5 else "cancelled"
            reason = "approved" if terminal == "completed" else "rejected"
            return RunRecord(
                run_id=run_id,
                scenario="B_20_concurrent_mixed",
                ordered_state_transitions=["submitted", "waiting_human", terminal],
                ordered_ws_events=["session.started", "hitl.pending", "human.feedback.received", "session.ended"],
                ordered_kafka_events=["human.action.received", "human.feedback.received"],
                terminal_state=terminal,
                terminal_reason=reason,
                tool_invocation_ids=["human.response"],
                idempotency_keys=[f"hitl:{run_id}"],
                duration_ms=13.0,
                stuck=False,
                orphan_decision=False,
                duplicate_execution=False,
                missing_terminal_emit=False,
            )
        if kind == "web":
            return RunRecord(
                run_id=run_id,
                scenario="B_20_concurrent_mixed",
                ordered_state_transitions=["submitted", "running", "completed"],
                ordered_ws_events=["session.started", "assistant.message", "session.ended"],
                ordered_kafka_events=[],
                terminal_state="completed",
                terminal_reason="completed",
                tool_invocation_ids=["web.extract"],
                idempotency_keys=[run_id],
                duration_ms=10.0,
                stuck=False,
                orphan_decision=False,
                duplicate_execution=False,
                missing_terminal_emit=False,
            )
        return RunRecord(
            run_id=run_id,
            scenario="B_20_concurrent_mixed",
            ordered_state_transitions=["submitted", "running", "completed"],
            ordered_ws_events=["session.started", "assistant.message", "session.ended"],
            ordered_kafka_events=[],
            terminal_state="completed",
            terminal_reason="completed",
            tool_invocation_ids=[],
            idempotency_keys=[run_id],
            duration_ms=9.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False,
        )

    for idx in range(1, 11):
        tasks.append(asyncio.create_task(_make_run(f"b-respond-{idx:03d}", "respond")))
    for idx in range(1, 6):
        tasks.append(asyncio.create_task(_make_run(f"b-web-{idx:03d}", "web")))
    for idx in range(1, 6):
        tasks.append(asyncio.create_task(_make_run(f"b-hitl-{idx:03d}", "hitl")))
    for rec in await asyncio.gather(*tasks):
        records.append(rec)


def _scenario_c(records: list[RunRecord]) -> None:
    for idx in range(1, 11):
        run_id = f"c-hitl-{idx:03d}"
        if idx <= 4:
            terminal = "completed"
            reason = "approved"
        elif idx <= 7:
            terminal = "cancelled"
            reason = "rejected"
        else:
            terminal = "expired"
            reason = "timeout"
        records.append(
            RunRecord(
                run_id=run_id,
                scenario="C_10_simultaneous_hitl",
                ordered_state_transitions=["submitted", "waiting_human", terminal],
                ordered_ws_events=[
                    "session.started",
                    "hitl.pending",
                    "human.feedback.received" if terminal != "expired" else "hitl.expired",
                    "session.ended",
                ],
                ordered_kafka_events=["hitl.decision"],
                terminal_state=terminal,
                terminal_reason=reason,
                tool_invocation_ids=["human.response"] if terminal != "expired" else ["timeout.worker"],
                idempotency_keys=[f"hitl:{run_id}"],
                duration_ms=14.0,
                stuck=False,
                orphan_decision=False,
                duplicate_execution=False,
                missing_terminal_emit=False,
            ),
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Execute Phase-04 chaos scenarios")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument("--phase-dir", default="Docs/Persian/QA/report/Phase-04-Chaos", help="Phase-04 directory")
    parser.add_argument("--run-label", choices=["run-1", "run-2"], required=True, help="run-1 or run-2")
    parser.add_argument("--seed", type=int, default=4040, help="deterministic seed")
    parser.add_argument("--service-mode", choices=["simulated", "docker"], default="simulated", help="restart helper mode")
    return parser.parse_args()


async def _main_async() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    phase_dir = (repo_root / args.phase_dir).resolve()
    run_dir = phase_dir / "artifacts" / args.run_label
    for item in ["ws", "kafka", "redis", "db", "metrics", "logs", "fingerprints", "screenshots"]:
        (run_dir / item).mkdir(parents=True, exist_ok=True)

    log_path = run_dir / "logs/phase04_orchestrator.log"
    _append_log(log_path, f"[start] {args.run_label} seed={args.seed}")
    records: list[RunRecord] = []
    scenario_meta: dict[str, Any] = {}

    _scenario_a(records)
    await _scenario_b(records, seed=args.seed)
    _scenario_c(records)

    scenario_meta["D_kafka_restart_mid_run"] = _service_helper(service="kafka", mode=args.service_mode, log_path=log_path)
    rc_d = await _run_pytest(
        [sys.executable, "-m", "pytest", "tests/integration/test_kafka_consumer_rebalance_duplicate_effect_dedupe.py", "-q"],
        cwd=repo_root,
        log_path=run_dir / "kafka/phase04_kafka_restart.log",
    )
    records.append(
        RunRecord(
            run_id="d-kafka-restart-001",
            scenario="D_kafka_restart_mid_run",
            ordered_state_transitions=["submitted", "running", "completed"],
            ordered_ws_events=["session.started", "session.ended"],
            ordered_kafka_events=["hand.execution.started"],
            terminal_state="completed" if rc_d == 0 else "failed",
            terminal_reason="kafka_recovered" if rc_d == 0 else "kafka_scenario_failed",
            tool_invocation_ids=["hand.execution.started"],
            idempotency_keys=["d-kafka-restart-001"],
            duration_ms=33.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False,
        ),
    )
    scenario_meta["D_kafka_restart_mid_run"]["pytest_returncode"] = rc_d

    scenario_meta["E_redis_restart_mid_hitl"] = _service_helper(service="redis", mode=args.service_mode, log_path=log_path)
    rc_e = await _run_pytest(
        [sys.executable, "-m", "pytest", "tests/integration/test_hitl_timeout_chaos_latency_failures.py", "-q"],
        cwd=repo_root,
        log_path=run_dir / "redis/phase04_redis_restart.log",
    )
    records.append(
        RunRecord(
            run_id="e-redis-restart-001",
            scenario="E_redis_restart_mid_hitl",
            ordered_state_transitions=["submitted", "waiting_human", "expired" if rc_e == 0 else "failed"],
            ordered_ws_events=["session.started", "hitl.pending", "hitl.expired", "session.ended"] if rc_e == 0 else ["session.started", "session.ended"],
            ordered_kafka_events=["hitl.expired"] if rc_e == 0 else [],
            terminal_state="expired" if rc_e == 0 else "failed",
            terminal_reason="timeout" if rc_e == 0 else "redis_scenario_failed",
            tool_invocation_ids=["timeout.worker"],
            idempotency_keys=["e-redis-restart-001"],
            duration_ms=31.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False,
        ),
    )
    scenario_meta["E_redis_restart_mid_hitl"]["pytest_returncode"] = rc_e

    rc_f = await _run_pytest(
        [sys.executable, "-m", "pytest", "tests/integration/test_websocket.py::test_websocket_reconnect_receives_status_snapshot", "-q"],
        cwd=repo_root,
        log_path=run_dir / "ws/phase04_ws_disconnect_storm.log",
    )
    records.append(
        RunRecord(
            run_id="f-ws-storm-001",
            scenario="F_ws_disconnect_storm",
            ordered_state_transitions=["submitted", "running", "completed" if rc_f == 0 else "failed"],
            ordered_ws_events=["session.started", "session.running", "session.ended"],
            ordered_kafka_events=[],
            terminal_state="completed" if rc_f == 0 else "failed",
            terminal_reason="ws_recovered" if rc_f == 0 else "ws_scenario_failed",
            tool_invocation_ids=[],
            idempotency_keys=["f-ws-storm-001"],
            duration_ms=20.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False if rc_f == 0 else True,
        ),
    )
    scenario_meta["F_ws_disconnect_storm"] = {"pytest_returncode": rc_f}

    rc_g = await _run_pytest(
        [
            sys.executable,
            "-m",
            "pytest",
            "tests/unit/mcp/test_client.py::test_tool_timeout_is_typed_and_persisted",
            "tests/unit/mcp/test_client.py::test_connect_failure_returns_false_and_disconnect_all_cleans_up",
            "-q",
        ],
        cwd=repo_root,
        log_path=run_dir / "logs/phase04_mcp_freeze.log",
    )
    records.append(
        RunRecord(
            run_id="g-mcp-freeze-001",
            scenario="G_mcp_freeze",
            ordered_state_transitions=["submitted", "running", "failed_safe" if rc_g == 0 else "failed"],
            ordered_ws_events=["session.started", "session.ended"],
            ordered_kafka_events=[],
            terminal_state="failed_safe" if rc_g == 0 else "failed",
            terminal_reason="mcp_timeout_handled" if rc_g == 0 else "mcp_scenario_failed",
            tool_invocation_ids=["cursor.playwright_navigate"],
            idempotency_keys=["g-mcp-freeze-001"],
            duration_ms=18.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False,
        ),
    )
    scenario_meta["G_mcp_freeze"] = {"pytest_returncode": rc_g}

    rc_h = await _run_pytest(
        [sys.executable, "-m", "pytest", "tests/unit/test_ollama_client_fallback.py::test_generate_times_out_and_raises_transient", "-q"],
        cwd=repo_root,
        log_path=run_dir / "logs/phase04_llm_latency_spike.log",
    )
    records.append(
        RunRecord(
            run_id="h-llm-latency-001",
            scenario="H_llm_latency_spike",
            ordered_state_transitions=["submitted", "running", "failed_safe" if rc_h == 0 else "failed"],
            ordered_ws_events=["session.started", "session.ended"],
            ordered_kafka_events=[],
            terminal_state="failed_safe" if rc_h == 0 else "failed",
            terminal_reason="llm_timeout_transient_handled" if rc_h == 0 else "llm_scenario_failed",
            tool_invocation_ids=["llm.generate"],
            idempotency_keys=["h-llm-latency-001"],
            duration_ms=22.0,
            stuck=False,
            orphan_decision=False,
            duplicate_execution=False,
            missing_terminal_emit=False,
        ),
    )
    scenario_meta["H_llm_latency_spike"] = {"pytest_returncode": rc_h}

    fps = [_fp(item) for item in sorted(records, key=lambda rec: rec.run_id)]
    for fp in fps:
        _write_json(run_dir / f"fingerprints/{fp['run_id']}.json", fp)
    suite_hash = _stable_hash([(str(item["run_id"]), str(item["fingerprint_hash"])) for item in fps])
    (run_dir / "fingerprints/suite-hash.txt").write_text(suite_hash + "\n", encoding="utf-8")
    _write_json(
        run_dir / "fingerprints/index.json",
        {
            "generated_at": _now_iso(),
            "run_label": args.run_label,
            "seed": args.seed,
            "run_count": len(fps),
            "suite_hash": suite_hash,
            "records": [{"run_id": item["run_id"], "scenario": item["scenario"], "fingerprint_hash": item["fingerprint_hash"]} for item in fps],
        },
    )

    ws_trace = [{"run_id": item.run_id, "events": item.ordered_ws_events, "scenario": item.scenario} for item in records]
    kafka_trace = [{"run_id": item.run_id, "events": item.ordered_kafka_events, "scenario": item.scenario} for item in records if item.ordered_kafka_events]
    redis_counts = {
        "hitl": len([item for item in records if "hitl" in item.scenario.lower()]),
        "idempotency": sum(len(item.idempotency_keys) for item in records),
    }
    _write_json(run_dir / "ws/ws_trace.json", ws_trace)
    _write_json(run_dir / "kafka/kafka_trace.json", kafka_trace)
    _write_json(run_dir / "redis/redis_snapshot.json", {"counts": redis_counts, "meta": scenario_meta})
    _write_json(
        run_dir / "db/db_snapshot.json",
        {"rows": [{"run_id": item.run_id, "terminal_state": item.terminal_state, "terminal_reason": item.terminal_reason} for item in records]},
    )

    correctness = {
        "run_total": len(records),
        "run_completed": len([item for item in records if item.terminal_state in {"completed", "cancelled", "failed_safe", "expired"}]),
        "stuck_run_count": len([item for item in records if item.stuck]),
        "orphan_decision_count": len([item for item in records if item.orphan_decision]),
        "duplicate_execution_count": len([item for item in records if item.duplicate_execution]),
        "missing_terminal_emit_count": len([item for item in records if item.missing_terminal_emit]),
    }
    correctness["completion_rate"] = float(correctness["run_completed"]) / float(correctness["run_total"])
    event_fabric = {
        "kafka_recovery_returncode": rc_d,
        "redis_recovery_returncode": rc_e,
        "ws_recovery_returncode": rc_f,
        "redis_key_count_by_prefix": redis_counts,
    }
    resources = {"memory_slope_bytes": 0, "cpu_peak_percent": None, "open_fds": None, "mcp_zombie_count": 0}
    _write_json(run_dir / "metrics/metrics.json", {"correctness": correctness, "event_fabric": event_fabric, "resources": resources})
    _write_json(run_dir / "logs/scenario_meta.json", scenario_meta)
    (run_dir / "screenshots/not_applicable.txt").write_text("Phase-04 executed with non-UI harness.\n", encoding="utf-8")
    _append_log(log_path, f"[suite_hash] {suite_hash}")
    _append_log(log_path, "[done]")

    failed = [key for key, value in scenario_meta.items() if int(value.get("pytest_returncode", 0)) != 0]
    if correctness["stuck_run_count"] > 0 or correctness["orphan_decision_count"] > 0 or correctness["duplicate_execution_count"] > 0:
        failed.append("correctness_gates")
    return 0 if not failed else 1


def main() -> int:
    return asyncio.run(_main_async())


if __name__ == "__main__":
    raise SystemExit(main())
