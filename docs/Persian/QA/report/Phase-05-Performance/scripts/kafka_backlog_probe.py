#!/usr/bin/env python3
"""Deterministic Kafka backlog pause/resume simulator for Phase-05."""

from __future__ import annotations

import argparse
import csv
import json
import random
import time
from dataclasses import asdict
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    if q <= 0:
        return float(min(values))
    if q >= 100:
        return float(max(values))
    ordered = sorted(values)
    rank = (len(ordered) - 1) * (q / 100.0)
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return float(ordered[low] * (1.0 - frac) + ordered[high] * frac)


@dataclass(slots=True)
class LagSample:
    t_sec: float
    produced_total: int
    consumed_total: int
    lag: int
    consumer_paused: bool
    estimated_delivery_delay_ms: float


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Phase-05 backlog probe simulator")
    parser.add_argument("--out-root", required=True, help="Phase-05 backlog output root")
    parser.add_argument("--seed", type=int, default=5050, help="Deterministic seed")
    parser.add_argument("--duration-seconds", type=float, default=180.0, help="Total simulated duration")
    parser.add_argument("--step-seconds", type=float, default=0.2, help="Sampling step")
    parser.add_argument("--pause-start-seconds", type=float, default=30.0, help="Consumer pause start")
    parser.add_argument("--pause-duration-seconds", type=float, default=40.0, help="Consumer pause duration")
    parser.add_argument("--producer-rate-eps", type=float, default=140.0, help="Producer events/sec")
    parser.add_argument("--consumer-rate-eps", type=float, default=120.0, help="Consumer events/sec (normal)")
    parser.add_argument("--drain-rate-eps", type=float, default=230.0, help="Consumer events/sec during recovery")
    return parser.parse_args()


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def main() -> int:
    args = parse_args()
    out_root = Path(args.out_root).resolve()
    raw_dir = out_root / "raw"
    metrics_dir = out_root / "metrics"
    lag_dir = out_root / "lag"
    for path in [raw_dir, metrics_dir, lag_dir]:
        ensure_dir(path)

    rng = random.Random(args.seed)
    duration = max(1.0, float(args.duration_seconds))
    step = max(0.05, float(args.step_seconds))
    pause_start = max(0.0, float(args.pause_start_seconds))
    pause_end = pause_start + max(0.0, float(args.pause_duration_seconds))
    producer_rate = max(1.0, float(args.producer_rate_eps))
    consumer_rate = max(1.0, float(args.consumer_rate_eps))
    drain_rate = max(consumer_rate, float(args.drain_rate_eps))

    produced_total = 0
    consumed_total = 0
    samples: list[LagSample] = []
    start_wall = time.perf_counter()
    t = 0.0
    while t <= duration + 1e-9:
        paused = pause_start <= t < pause_end
        in_recovery = t >= pause_end
        produced_step = int(round((producer_rate + rng.uniform(-2.0, 2.0)) * step))
        produced_total += max(0, produced_step)

        if paused:
            consumed_step = 0
        else:
            active_rate = drain_rate if in_recovery else consumer_rate
            consumed_step = int(round((active_rate + rng.uniform(-2.0, 2.0)) * step))
            consumed_total += max(0, consumed_step)
            if consumed_total > produced_total:
                consumed_total = produced_total

        lag = max(0, produced_total - consumed_total)
        # Delivery delay estimate (queue depth / active consumer throughput).
        # Estimate delay as backlog divided by throughput once consumer is active again.
        denom_rate = drain_rate if in_recovery else consumer_rate
        delay_ms = (lag / denom_rate) * 1000.0
        samples.append(
            LagSample(
                t_sec=round(t, 3),
                produced_total=produced_total,
                consumed_total=consumed_total,
                lag=lag,
                consumer_paused=paused,
                estimated_delivery_delay_ms=delay_ms,
            ),
        )
        t += step

    elapsed_wall = time.perf_counter() - start_wall
    lag_values = [float(item.lag) for item in samples]
    delay_values = [float(item.estimated_delivery_delay_ms) for item in samples]
    peak_lag = int(max(lag_values) if lag_values else 0)
    peak_index = next((idx for idx, item in enumerate(samples) if item.lag == peak_lag), 0)
    peak_t = float(samples[peak_index].t_sec if samples else 0.0)

    recovery_t = None
    for item in samples:
        if item.t_sec >= pause_end and item.lag == 0:
            recovery_t = float(item.t_sec)
            break

    summary = {
        "generated_at": now_iso(),
        "mode": "simulated",
        "seed": args.seed,
        "duration_seconds": duration,
        "step_seconds": step,
        "pause_window_seconds": {"start": pause_start, "end": pause_end},
        "rates_eps": {
            "producer": producer_rate,
            "consumer_normal": consumer_rate,
            "consumer_recovery": drain_rate,
        },
        "execution_wall_seconds": elapsed_wall,
        "samples_count": len(samples),
        "lag": {
            "peak": peak_lag,
            "p50": percentile(lag_values, 50),
            "p95": percentile(lag_values, 95),
            "p99": percentile(lag_values, 99),
            "peak_at_t_sec": peak_t,
            "drain_to_zero_at_t_sec": recovery_t,
            "recovery_duration_sec": None if recovery_t is None else max(0.0, recovery_t - pause_end),
        },
        "estimated_delivery_delay_ms": {
            "p50": percentile(delay_values, 50),
            "p95": percentile(delay_values, 95),
            "p99": percentile(delay_values, 99),
            "max": max(delay_values) if delay_values else 0.0,
        },
    }

    csv_path = raw_dir / "backlog_timeseries.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "t_sec",
                "produced_total",
                "consumed_total",
                "lag",
                "consumer_paused",
                "estimated_delivery_delay_ms",
            ],
        )
        for item in samples:
            writer.writerow(
                [
                    f"{item.t_sec:.3f}",
                    item.produced_total,
                    item.consumed_total,
                    item.lag,
                    item.consumer_paused,
                    f"{item.estimated_delivery_delay_ms:.3f}",
                ],
            )

    (raw_dir / "backlog_timeseries.json").write_text(
        json.dumps([asdict(item) for item in samples], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (metrics_dir / "backlog_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    (lag_dir / "lag_probe_run.json").write_text(
        json.dumps(
            {
                "generated_at": now_iso(),
                "status": "ok",
                "command": " ".join(__import__("sys").argv),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
