# Phase 05 WS Latency

## Measurement Method
- Server timestamp: `emit_ns` (EventEmitter patch)
- Client timestamp: `recv_ns` (ws_probe_loop)
- Formula: `(recv_ns - emit_ns) / 1_000_000`
- Raw sample files:
  - `artifacts/phase-05/run-10/ws/ws_latency_samples.csv`
  - `artifacts/phase-05/run-50/ws/ws_latency_samples.csv`
  - `artifacts/phase-05/soak-20min/ws/ws_latency_samples.csv`

## Distribution
| Scenario | p50 | p95 | p99 | max | Budget (<200ms) |
|---|---:|---:|---:|---:|---|
| run-10 | 0.90 ms | 1456.95 ms | 2245.11 ms | 2968.29 ms | FAIL |
| run-50 | 6.37 ms | 11155.20 ms | 13726.81 ms | 16121.12 ms | FAIL |
| soak-20min | 436.45 ms | 1831.12 ms | 2418.30 ms | 3831.87 ms | FAIL |

## نتیجه
- WS budget فقط در run-10 پاس شد.
- در load بالاتر/طولانی tail WS بالا می‌رود (run-50 و soak fail).
- event-type breakdown:
  - `artifacts/phase-05/diffs/run-10_ws_event_type_stats.json`
  - `artifacts/phase-05/diffs/run-50_ws_event_type_stats.json`
  - `artifacts/phase-05/diffs/soak-20min_ws_event_type_stats.json`
