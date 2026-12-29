#!/usr/bin/env python3
"""Synthetic Phase9 load generator (non-destructive)."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from statistics import mean


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic Phase9 soak metrics snapshot")
    parser.add_argument("--iterations", type=int, default=200)
    parser.add_argument("--seed", type=int, default=9)
    parser.add_argument("--out", default="load/phase9/phase9_soak_metrics_snapshot.json")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    lag_samples = [max(0, int(rng.gauss(30, 12))) for _ in range(max(1, args.iterations))]
    dlq_samples = [max(0.0, rng.gauss(1.1, 0.35)) for _ in range(max(1, args.iterations))]
    contention_samples = [max(0.0, rng.gauss(0.03, 0.01)) for _ in range(max(1, args.iterations))]

    payload = {
        "window": f"synthetic-{args.iterations}",
        "kafka_lag_max": max(lag_samples),
        "retry_tier_depth": {
            "t1": int(max(0, mean(lag_samples) // 10)),
            "t2": int(max(0, mean(lag_samples) // 20)),
            "t3": int(max(0, mean(lag_samples) // 40)),
        },
        "dlq_rate_per_1k": round(mean(dlq_samples), 3),
        "redis_lock_contention_rate": round(mean(contention_samples), 4),
        "hitl_pending": int(max(0, mean(lag_samples) // 30)),
        "teacher_latency_p95_ms": 180,
        "judge_latency_p95_ms": 210,
    }

    out_path = Path(args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
