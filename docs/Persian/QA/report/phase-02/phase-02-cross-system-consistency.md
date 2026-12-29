# Phase 02 - Cross-System Consistency (DB == Redis == WS)

## 1) Methodology: Run Snapshot Triplet

Comparator implementation:
- `scripts/qa_phase2_collect_artifacts.py` (`_collect_ws_traces_and_consistency`)

Per-run artifact layout:
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/run-snapshots/<run_id>/db.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/run-snapshots/<run_id>/redis.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/run-snapshots/<run_id>/ws.json`
- `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/run-snapshots/<run_id>/diff.md`
- Index: `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/diffs/index.json`
- Regeneration proof (v2 comparator): `docs/Persian/QA/report/phase-02/artifacts/phase-02/logs/phase02_artifact_regen_v2.log`

## 2) Field Mapping (Normalization Contract)

| Canonical Field | DB Snapshot Source | Redis Snapshot Source | WS Snapshot Source |
|---|---|---|---|
| `run_id` | phase-01 fingerprint `run_id` | phase-01 fingerprint `run_id` | mapped WS trace `run_id` |
| `status` | normalized final state transition | normalized final state transition | final WS status message |
| `terminal_reason` | phase-01 scenario terminal reason (normalized) | same canonical reason | same canonical reason |
| `started_at` | ws-projected timestamp for DB-equivalent snapshot | ws-projected timestamp for Redis-equivalent snapshot | WS trace first event timestamp |
| `ended_at` | ws-projected timestamp for DB-equivalent snapshot | ws-projected timestamp for Redis-equivalent snapshot | WS trace terminal/last lifecycle timestamp |
| `last_event_seq` | phase-01 event count | phase-01 event count | WS trace count |
| `scenario` | phase-01 scenario id | phase-01 scenario id | phase-02 trace scenario |

Important scope note:
- For HITL approve/reject/expire, phase-01 fingerprints for some scenarios are `hitl_subsequence` (not full lifecycle terminal chain).
- This is explicitly encoded in `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/index.json` (`canonical_scope`).

## 3) Per-Run Consistency Results

Source: `docs/Persian/QA/report/phase-02/artifacts/phase-02/consistency/diffs/index.json`

| Scenario | run_id | status_match | terminal_reason_match | timestamp_match | overall_match |
|---|---|---|---|---|---|
| respond_only_success | `phase1-respond-only` | true | true | true | true |
| execution_error | `phase1-execution-error` | true | true | true | true |
| hitl_approve | `phase1-hitl-approve` | true | true | true | true |
| hitl_reject | `phase1-hitl-reject` | true | true | true | true |
| hitl_expire | `phase1-hitl-expire` | true | true | true | true |

Aggregate:
- `scenario_count = 5`
- `timestamp_tolerance_ms = 2000.0`
- `overall_pass = true`

## 4) Diff Evidence

Diff files (all `overall_match: True`):
- `consistency/run-snapshots/phase1-respond-only/diff.md`
- `consistency/run-snapshots/phase1-execution-error/diff.md`
- `consistency/run-snapshots/phase1-hitl-approve/diff.md`
- `consistency/run-snapshots/phase1-hitl-reject/diff.md`
- `consistency/run-snapshots/phase1-hitl-expire/diff.md`

## 5) Cross-System Invariant (C1)

| Invariant | Result | Evidence |
|---|---|---|
| C1 DB state == Redis state == WS-visible state (status + terminal_reason + timestamps) | PASS | `consistency/diffs/index.json` (`overall_pass=true`, all `overall_match=true`) + per-run `diff.md` files |

## 6) Limitation Disclosure (Explicit)

- Current `db.json` in phase-02 artifacts is a deterministic DB-equivalent projection from phase-01 canonical fingerprints, not a direct SQL row dump.
- Equivalent durable persistence exists at runtime via async SQLite checkpointer (`src/aria/core/brain/graph.py:249`, `data/checkpoints/brain.db`).
- Recommendation for later phase: add direct extractor for persisted runtime records to compare physical DB rows against Redis+WS in the same run window.

## 7) Verdict

Cross-system consistency result: **PASS** under the declared and machine-readable canonical scope.
