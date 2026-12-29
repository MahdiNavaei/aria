#!/usr/bin/env python3
"""Lightweight metrics collector for Phase-05 performance runs."""

from __future__ import annotations

import argparse
import csv
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psutil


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
    weight = rank - low
    return float(ordered[low] * (1.0 - weight) + ordered[high] * weight)


def linear_slope(points: list[tuple[float, float]]) -> float:
    """Return slope in y per second for (t, y) points."""
    if len(points) < 2:
        return 0.0
    n = float(len(points))
    sum_x = sum(item[0] for item in points)
    sum_y = sum(item[1] for item in points)
    sum_xy = sum(item[0] * item[1] for item in points)
    sum_x2 = sum(item[0] * item[0] for item in points)
    denom = (n * sum_x2) - (sum_x * sum_x)
    if denom == 0:
        return 0.0
    return ((n * sum_xy) - (sum_x * sum_y)) / denom


@dataclass(slots=True)
class Sample:
    ts_wall: str
    ts_monotonic: float
    process_cpu_percent: float
    system_cpu_percent: float
    rss_bytes: int
    vms_bytes: int
    num_threads: int
    num_handles: int | None
    open_files: int
    num_fds: int | None


class MetricsCollector:
    def __init__(self, *, interval_seconds: float = 0.5, pid: int | None = None) -> None:
        self.interval_seconds = max(0.1, float(interval_seconds))
        self.proc = psutil.Process(pid or psutil.Process().pid)
        self.samples: list[Sample] = []
        self._running = False

    def capture_once(self) -> Sample:
        proc_cpu = float(self.proc.cpu_percent(interval=None))
        sys_cpu = float(psutil.cpu_percent(interval=None))
        mem = self.proc.memory_info()
        num_handles = None
        if hasattr(self.proc, "num_handles"):
            try:
                num_handles = int(self.proc.num_handles())  # type: ignore[attr-defined]
            except Exception:
                num_handles = None
        num_fds = None
        if hasattr(self.proc, "num_fds"):
            try:
                num_fds = int(self.proc.num_fds())  # type: ignore[attr-defined]
            except Exception:
                num_fds = None
        try:
            open_files = len(self.proc.open_files())
        except Exception:
            open_files = 0
        sample = Sample(
            ts_wall=now_iso(),
            ts_monotonic=time.perf_counter(),
            process_cpu_percent=proc_cpu,
            system_cpu_percent=sys_cpu,
            rss_bytes=int(mem.rss),
            vms_bytes=int(mem.vms),
            num_threads=int(self.proc.num_threads()),
            num_handles=num_handles,
            open_files=int(open_files),
            num_fds=num_fds,
        )
        self.samples.append(sample)
        return sample

    def run_for_duration(self, duration_seconds: float) -> None:
        self._running = True
        end_at = time.perf_counter() + max(0.0, float(duration_seconds))
        self.capture_once()
        while self._running and time.perf_counter() < end_at:
            time.sleep(self.interval_seconds)
            self.capture_once()
        self._running = False

    def stop(self) -> None:
        self._running = False

    def summary(self) -> dict[str, Any]:
        if not self.samples:
            return {
                "sample_count": 0,
                "duration_seconds": 0.0,
                "system_cpu_p50": 0.0,
                "system_cpu_p95": 0.0,
                "system_cpu_p99": 0.0,
                "system_cpu_max": 0.0,
                "sustained_cpu_over_80_ratio": 0.0,
                "rss_start_bytes": 0,
                "rss_end_bytes": 0,
                "rss_slope_bytes_per_sec": 0.0,
            }
        start_t = self.samples[0].ts_monotonic
        end_t = self.samples[-1].ts_monotonic
        duration = max(0.0, end_t - start_t)
        system_cpu = [item.system_cpu_percent for item in self.samples]
        process_cpu = [item.process_cpu_percent for item in self.samples]
        rss_points = [(item.ts_monotonic - start_t, float(item.rss_bytes)) for item in self.samples]
        over_80 = len([value for value in system_cpu if value >= 80.0])
        return {
            "sample_count": len(self.samples),
            "duration_seconds": duration,
            "system_cpu_p50": percentile(system_cpu, 50),
            "system_cpu_p95": percentile(system_cpu, 95),
            "system_cpu_p99": percentile(system_cpu, 99),
            "system_cpu_max": max(system_cpu),
            "process_cpu_p50": percentile(process_cpu, 50),
            "process_cpu_p95": percentile(process_cpu, 95),
            "process_cpu_p99": percentile(process_cpu, 99),
            "process_cpu_max": max(process_cpu),
            "sustained_cpu_over_80_ratio": float(over_80) / float(len(system_cpu)),
            "rss_start_bytes": int(self.samples[0].rss_bytes),
            "rss_end_bytes": int(self.samples[-1].rss_bytes),
            "rss_delta_bytes": int(self.samples[-1].rss_bytes - self.samples[0].rss_bytes),
            "rss_slope_bytes_per_sec": linear_slope(rss_points),
            "open_files_max": max(item.open_files for item in self.samples),
            "threads_max": max(item.num_threads for item in self.samples),
            "num_handles_max": max((item.num_handles or 0) for item in self.samples),
            "num_fds_max": max((item.num_fds or 0) for item in self.samples),
        }

    def write_csv(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(
                [
                    "ts_wall",
                    "ts_monotonic",
                    "process_cpu_percent",
                    "system_cpu_percent",
                    "rss_bytes",
                    "vms_bytes",
                    "num_threads",
                    "num_handles",
                    "open_files",
                    "num_fds",
                ],
            )
            for item in self.samples:
                writer.writerow(
                    [
                        item.ts_wall,
                        f"{item.ts_monotonic:.6f}",
                        f"{item.process_cpu_percent:.4f}",
                        f"{item.system_cpu_percent:.4f}",
                        item.rss_bytes,
                        item.vms_bytes,
                        item.num_threads,
                        "" if item.num_handles is None else item.num_handles,
                        item.open_files,
                        "" if item.num_fds is None else item.num_fds,
                    ],
                )

    def write_summary_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.summary(), ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Standalone metrics collector sampler")
    parser.add_argument("--duration-seconds", type=float, required=True, help="Sampling duration")
    parser.add_argument("--interval-seconds", type=float, default=0.5, help="Sampling interval")
    parser.add_argument("--csv-out", required=True, help="CSV output path")
    parser.add_argument("--summary-out", required=True, help="Summary JSON output path")
    parser.add_argument("--pid", type=int, default=None, help="Target process pid")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    collector = MetricsCollector(interval_seconds=args.interval_seconds, pid=args.pid)
    collector.run_for_duration(args.duration_seconds)
    collector.write_csv(Path(args.csv_out))
    collector.write_summary_json(Path(args.summary_out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
