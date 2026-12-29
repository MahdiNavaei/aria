# Phase 9 Soak Plan

## Duration
- Minimum: 24h
- Extended: 48h

## Workload Profile
- Concurrent runs: configurable (default 50)
- Mixed actions: create, execute, report polling, share generation
- Injected faults: tool failures, integration disconnects, transient retries

## Monitors
- Kafka lag
- Retry tier depth
- DLQ rate
- Redis contention/latency
- HITL pending backlog
- Teacher/Judge latency and cost drift (if enabled)

## Pass Criteria
- No unbounded lag growth.
- DLQ growth remains within thresholds.
- No lock contention runaway.
- No monotonicity violations in run status.
