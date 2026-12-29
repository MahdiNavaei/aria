# Phase 01 - Boot Determinism (Upgraded: Hook + Dependency Hash + Variance Watch)

## 1) Method

Script:
- `scripts/qa_phase1_boot_determinism.py`

Run:
- `5` restart-equivalent probes

Outputs:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/*.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`

Hash bases:
1. Hook order hash (framework/lifespan milestones)
2. Dependency readiness order hash (Redis/Kafka/MCP readiness milestones)

## 2) Canonical Milestones

### 2.1 Hook order (canonical)
1. `testclient.start`
2. `startup.hardening.checks.completed`
3. `hitl.timeout.worker.start.requested`
4. `lifespan.entered`
5. `health.checked`
6. `api.ready`
7. `hitl.timeout.worker.stop.requested`
8. `lifespan.exited`

### 2.2 Dependency readiness order (canonical)
1. `redis.connected`
2. `redis.ready_write`
3. `kafka.connected`
4. `kafka.consumer.ready`
5. `kafka.producer.ready`
6. `mcp.registry.loaded`
7. `mcp.sandbox.ready`

### 2.3 Auditable readiness definitions

| Milestone | Readiness definition | Proof operation | Raw evidence location |
|---|---|---|---|
| `redis.connected` | state-store instance acquired and backend resolved | `get_state_store()` success | `boot_run_*.json -> dependency_readiness.proofs.redis.connected` |
| `redis.ready_write` | backend can persist and restore probe payload | `cache_set -> cache_get -> cache_delete` with `run_id` match | `boot_run_*.json -> dependency_readiness.proofs.redis.ready_write` |
| `kafka.connected` | event-bus adapter resolved and subscription API available | `get_event_bus()` success + backend metadata captured | `boot_run_*.json -> dependency_readiness.proofs.kafka.connected` |
| `kafka.consumer.ready` | consumer path receives probe after subscription | bounded wait on subscribed handler consuming probe payload | `boot_run_*.json -> dependency_readiness.proofs.kafka.consumer.ready` |
| `kafka.producer.ready` | producer path accepted publish and roundtrip completed | `publish()` success + paired consume roundtrip | `boot_run_*.json -> dependency_readiness.proofs.kafka.producer.ready` |
| `mcp.registry.loaded` | MCP health snapshot is available | `get_mcp_client().get_health_snapshot()` | `boot_run_*.json -> dependency_readiness.proofs.mcp.registry.loaded` |
| `mcp.sandbox.ready` | sandbox enforcement probe passed; optional noop MCP tool probe if session exists | `run_sandbox_enforcement_probe()` pass + noop probe not failed | `boot_run_*.json -> dependency_readiness.proofs.mcp.sandbox.ready` |

Notes:
- In this deterministic local probe, MCP is disconnected; noop tool call probe is recorded as `skipped_no_connected_session` and does not introduce external dependency.
- `kafka.*` milestones are canonical names; in this run backend is `inmemory` (equivalent event-fabric readiness mode).

## 3) 5-Run Hash Proof

Reference:
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`
- `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`

### 3.1 Hook order hash
- Hash value (all runs):
  - `cfe19306ac0c3656a8de71fa9029462b21c70b3d1e90ed7502fa1ec375647b25`
- `hook_hash_consistent = true`

### 3.2 Dependency readiness order hash
- Hash value (all runs):
  - `86ecf7275cfb79acad5b0ed7caa8de8eadba56214e7e8939dcb1403ed7718522`
- `dependency_hash_consistent = true`

### 3.3 Overall
- `overall_pass = true`

## 4) Boot Readiness Variance Watch (Advisory)

From `boot_hash_summary.json`:
- `boot_ready_ms = [11.249, 12.402, 34.355, 1161.885, 3087.545]`
- `boot_ready_p50_ms = 34.355`
- `boot_ready_p95_ms = 2702.413`
- `boot_readiness_variance_watch.status = watch`
- `boot_readiness_variance_watch.triggered_rules = [p95_to_p50_ratio, spread_ms]`
- `boot_readiness_variance_watch.p95_to_p50_ratio = 78.661` (threshold `10.0`)
- `boot_readiness_variance_watch.spread_ms = 3076.296` (threshold `500.0`)

Interpretation:
- Determinism gate remains PASS because order hashes are stable across 5 runs.
- Latency variance is explicitly flagged as WATCH for Ops follow-up.
- This watch is advisory and does not weaken Phase 1 safety/lifecycle gates.

## 5) Raw Evidence Paths

- Run artifacts:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_run_1.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_run_2.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_run_3.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_run_4.json`
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_run_5.json`
- Summary:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/boot/boot_hash_summary.json`
- Fingerprint-side hash pack:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/boot_order_hashes.json`
- Execution log:
  - `Docs/Persian/QA/report/phase-01/artifacts/phase-01/logs/phase01_feedback_closure.log`

## 6) PASS/FAIL

- Hook order determinism (5 runs): PASS
- Dependency readiness order determinism (5 runs): PASS
- Boot readiness variance watch: WATCH (non-blocking advisory)
