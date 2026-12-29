# ARIA QA — Phase 4: Chaos & Concurrency Torture (Determinism + Resilience Under Failure) (Enterprise-Strict)

**Goal:** Intentionally break ARIA under controlled chaos and concurrency to prove it remains correct, safe, and deterministic: no stuck runs, no orphan decisions, no double execution, no runaway memory/Redis growth, and reproducible outcomes across repeated chaos runs.

> ✅ Output of this phase is **“Chaos Survival Score”** (0–100) plus a full evidence pack.  
> ❌ If Phase 4 has BLOCKER/HIGH failures, stop and fix before proceeding.

---

## 0) Scope & Non-Scope

### In Scope
- Concurrency correctness for runs and HITL
- Fault injection: Kafka restart, Redis restart, WS disconnect storm, MCP freeze, LLM latency spikes
- Determinism under chaos: run chaos twice and compare fingerprints/hashes
- Resource stability trends (bounded): memory slope, Redis key explosion guard
- Evidence-driven fixes + deterministic regression tests

### Out of Scope (Phase 4)
- Long soak endurance (≥ hours) — handled in Performance/Soak phase
- Deep security hardening — handled in Safety phase
- UX polish — handled in UI phase (except “no ambiguous stuck state” warnings)
- Formal verification — handled in earlier phases

---

## 1) Hard Rules (STRICT)

1. **No vague claims.** Every outcome must be backed by evidence: logs, traces, metrics, hashes.
2. **Determinism first.** If the same chaos suite produces different fingerprints across two runs (under same seed/config), that is a **BLOCKER** unless explicitly explained (e.g., expected nondeterministic external dependency).
3. **No dangerous actions on real systems.** Chaos must run in a safe test environment (local/staging with controlled resources).
4. **Do not degrade safety controls.** Never bypass policy/HITL to “make tests easier”.
5. Any BLOCKER/HIGH failure must be fixed in this phase with regression tests.
6. Avoid flaky tests:
   - Use bounded retries and explicit readiness checks
   - Avoid arbitrary sleeps; if needed, justify and cap them
7. All outputs MUST be written under:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-04-context-understanding.md
    phase-04-chaos-plan.md
    phase-04-scenarios.md
    phase-04-fault-injection-tooling.md
    phase-04-metrics-and-thresholds.md
    phase-04-determinism-comparator.md
    phase-04-results-run-1.md
    phase-04-results-run-2.md
    phase-04-fixes.md
    phase-04-regression-suite.md
    phase-04-score.md
    phase-04-summary.md
    artifacts/
      phase-04/
        scripts/
        run-1/
          ws/
          kafka/
          redis/
          db/
          metrics/
          logs/
          fingerprints/
          screenshots/
        run-2/
          ws/
          kafka/
          redis/
          db/
          metrics/
          logs/
          fingerprints/
          screenshots/
        diffs/
        charts/
```

---

## 3) Phase Preconditions (Mandatory Context Load)

Before running chaos, Codex MUST:

1. Recursively read: `D:\Projects\WorkFinder\Docs\Persian\`
2. Read relevant phase reports for:
   - lifecycle invariants (Phase 1)
   - event fabric invariants (Phase 2)
   - safety envelope invariants (Phase 3)
3. Identify:
   - how to start/stop backend services
   - Kafka/Redis topology and restart procedures
   - WS endpoints and how to collect WS events
   - where run/session states are persisted (DB)
   - how to trigger runs programmatically (API or internal harness)
   - MCP runner process model (how to pause/freeze safely)
   - LLM client settings for latency/timeout injection (or mock adapter)

Then write:
✅ `phase-04-context-understanding.md` (environment, entrypoints, risk boundaries, tooling map)

---

## 4) Chaos Safety Guardrails (Must Implement)

### 4.1 Test Environment Constraints
- Use a dedicated QA/staging environment or local container stack
- Use test tenants only
- Use test artifacts paths only
- Never use real credentials/tokens

### 4.2 Kill-switch
A hard stop mechanism must exist:
- abort all active runs
- stop MCP tasks
- stop chaos runner
- restore services (Kafka/Redis) to healthy

Document it in: `phase-04-chaos-plan.md`

---

## 5) Metrics, Thresholds, and Pass/Fail Gates

Create:
✅ `phase-04-metrics-and-thresholds.md`

### Required metrics (minimum)
**Correctness:**
- run completion rate
- stuck run count (timeout > threshold)
- orphan decision count (HITL pending unresolved beyond timeout)
- duplicate execution count (same action/tool executed twice for same idempotency key)
- missing terminal emit count

**Event Fabric:**
- Kafka lag spikes and recovery time
- Redis key count by prefix (explosion guard)
- WS disconnect/reconnect recovery correctness

**Resources:**
- memory slope (RSS trend): must not show linear growth over suite duration
- CPU peaks (informational)
- open file descriptors / process count (if available)
- MCP subprocess zombie count (must be 0)

### Pass/Fail gates (suggested defaults)
- **BLOCKER** if:
  - any stuck run remains unresolved after max timeout
  - any double execution of side-effecting action
  - any missing terminal emit
  - determinism comparator mismatch without approved explanation
  - Redis key explosion (unbounded growth or >X% increase per run beyond expected)
- **HIGH** if:
  - intermittent WS replay inconsistencies
  - Kafka lag not recovering within threshold
  - HITL orphan decisions resolved but late/unreliable
- **MED/LOW** for non-critical degradations with mitigation plan

---

## 6) Determinism Fingerprints (Creative Core)

### 6.1 Per-Run Fingerprint
For each run_id, compute a normalized fingerprint:

- ordered state transitions (normalized)
- ordered WS lifecycle events (names + key fields)
- ordered Kafka event envelope sequence (topic + type + idempotency key)
- run outcome: terminal state + terminal reason code
- action/tool invocation IDs (sorted)

Serialize to:
`artifacts/phase-04/run-*/fingerprints/<run_id>.json`

### 6.2 Suite Hash
Compute a suite-level hash:
- stable hash of concatenated per-run fingerprints (sorted by run_id)

Store:
`artifacts/phase-04/run-*/fingerprints/suite-hash.txt`

### 6.3 Determinism Comparator
Run the entire chaos suite twice (run-1 and run-2) with same config/seed.  
Compare:
- suite hash
- per-run fingerprints for mismatches
- “allowed jitter” fields must be excluded (timestamps, random ids if unavoidable)

Write:
✅ `phase-04-determinism-comparator.md`  
Include diff summaries under `artifacts/phase-04/diffs/`

---

## 7) Chaos Scenarios (Required)

Create:
✅ `phase-04-scenarios.md`

Each scenario must specify:
- how to trigger
- concurrency level
- fault injection timing
- expected invariants
- evidence capture points
- max runtime + abort criteria

### Scenario A — 30 Respond-Only Sequential
- 30 runs sequentially with minimal tool usage
- Verify: completion, no memory slope, no missing emits, no duplicates

### Scenario B — 20 Concurrent Mixed Runs
- 20 simultaneous runs mixed across:
  - respond-only
  - lightweight web read (no external dependency if possible; use local mock page)
  - HITL-needed action (some)
- Verify: no stuck runs, no cross-run contamination, Kafka lag recovers, Redis stable

### Scenario C — 10 Simultaneous HITL
- trigger 10 HITL pending states concurrently
- actions:
  - approve some
  - reject some
  - let some expire
- Verify: no orphan decision, deterministic resolution, no duplicate approvals

### Scenario D — Kafka Restart Mid-Run
- during active runs, restart Kafka broker (or simulate consumer stall)
- Verify: no lost events, no duplicates, recovery time within threshold, no stuck runs

### Scenario E — Redis Restart Mid-HITL
- while HITL pending, restart Redis
- Verify: state resumes safely OR fails safe with explicit terminal; no silent corruption

### Scenario F — WS Disconnect Storm
- drop WS connections repeatedly while runs are emitting events
- Verify: replay integrity, no missing terminal in UI-visible stream, no duplicates

### Scenario G — MCP Freeze
- simulate MCP runner freeze:
  - delay tool execution
  - block responses
- Verify: timeouts enforced, no zombie tasks, run resolves deterministically (fail safe or recover)

### Scenario H — LLM Latency Spike Injection
- inject p95/p99 latency spikes (mock adapter or configurable delay)
- Verify: timeouts and retries behave correctly; no duplicate tool actions; no stuck run

---

## 8) Fault Injection Tooling (What Codex Must Build)

Create:
✅ `phase-04-fault-injection-tooling.md`

Codex MUST implement or wire up (minimal versions):
1. **Chaos Orchestrator Script**
   - launches scenarios
   - controls concurrency
   - collects evidence artifacts
   - supports deterministic seed
2. **Service Control Helpers**
   - restart Kafka
   - restart Redis
   - pause/unpause WS client
3. **WS Trace Collector**
   - capture WS events for each run_id
4. **Kafka Trace Collector**
   - dump relevant topics/consumer lag snapshots
5. **Redis Snapshotter**
   - key counts by prefix
   - key snapshots for active run_ids
6. **Metrics Collector**
   - container stats (cpu/mem)
   - application metrics if exposed
7. **Fingerprint Generator + Comparator**
   - per-run fingerprints
   - suite hash
   - diff report

All scripts must be stored under:
- `Docs/Persian/QA/report/artifacts/phase-04/scripts/` (or repo convention)

---

## 9) Evidence Capture Requirements

For each run (and per scenario batch) capture:
- WS event trace (JSON)
- Kafka event sequence dump (JSON or text) + lag snapshots
- Redis key snapshot (counts by prefix + relevant keys)
- DB run/session row snapshot
- App logs filtered by correlation_id/run_id
- System metrics snapshots (RSS/CPU)
- Screenshots if UI involved

Store under:
`artifacts/phase-04/run-*/...`

---

## 10) Fix Loop Policy (Mandatory)

If any scenario fails:
1. Identify root cause (with evidence references)
2. Fix minimally
3. Add regression test or scenario guard
4. Re-run the failing scenario
5. Re-run a minimal regression sweep:
   - 5 respond-only runs
   - 5 HITL runs
   - WS disconnect mini-storm
6. Update reports and diffs

Document:
✅ `phase-04-fixes.md` with issue IDs P4-001… including before/after evidence and files changed.

---

## 11) Reports Required (Run 1 + Run 2)

Codex MUST produce:
- ✅ `phase-04-results-run-1.md`
- ✅ `phase-04-results-run-2.md`

Each must include:
- environment details (commit sha, config)
- scenario-by-scenario results
- per-scenario tables: pass/fail, stuck runs, duplicates, lag recovery, redis key deltas
- links to artifacts (paths)
- list of any anomalies

---

## 12) Chaos Survival Score Model

Create:
✅ `phase-04-score.md`

### Suggested scoring (0–100)
- Correctness & completion (30)
- No duplicates / idempotency integrity (20)
- HITL chaos resolution (15)
- Event fabric recovery (Kafka/WS) (15)
- Resource stability (memory/redis) (10)
- Determinism (suite hash match) (10)

**Automatic No-Go rules:**
- any BLOCKER => score capped at 49
- determinism mismatch => score capped at 59 unless explicitly approved as “expected nondeterminism” (rare)

---

## 13) Final Summary

Create:
✅ `phase-04-summary.md`

Include:
- final score
- blockers found (must be none for pass)
- fixes applied (issue IDs)
- remaining risks and mitigation plan
- recommendation: proceed / conditionally proceed / stop

---

# R&D Add-ons (Optional but High-Value)

1. **Chaos Seed Registry:** store random seed and scenario config as a replayable artifact (`suite-config.json`).
2. **Nondeterminism Heatmap:** track which components caused fingerprint diffs (WS vs Kafka vs Redis vs DB).
3. **Automatic “Stuck Run Reaper” Audit:** ensure watchdog handles orphan runs cleanly.
4. **Redis Explosion Guard in CI:** fail if key growth exceeds expected bounds per run.
5. **Golden Chaos Subset:** a smaller 5-minute chaos suite to run on every PR.

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as QA Owner for ARIA (repo root: D:\Projects\WorkFinder).
Execute ARIA QA Phase 4 — Chaos & Concurrency Torture and produce complete evidence-backed reports.

ABSOLUTE RULES:
1) No vague language. Every claim must be backed by evidence (traces, logs, metrics, hashes).
2) Determinism is mandatory: run the chaos suite twice with same config/seed and compare suite hashes.
3) BLOCKER/HIGH failures must be fixed with regression tests in this phase.
4) Use a safe QA/staging/local environment only. No real credentials or dangerous actions.
5) Do not weaken safety controls or bypass HITL.
6) Avoid flaky tests; use bounded waits and readiness checks.
7) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\

PHASE 4 GOAL:
Break the system intentionally and prove it survives:
Scenarios:
- 30 respond-only sequential
- 20 concurrent mixed runs
- 10 simultaneous HITL
- Kafka restart mid-run
- Redis restart mid-HITL
- WS disconnect storm
- MCP freeze
- LLM latency spike injection
Checks:
- no stuck run
- no orphan decision
- no double execution
- no memory growth trend
- no Redis key explosion
Determinism comparator:
- run same chaos twice -> suite hash compare and per-run fingerprint diffs

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Read Docs\Persian (all reports) and prior QA outputs.
B) Identify how to start/stop services, trigger runs, collect WS/Kafka/Redis/DB evidence, and inject faults.
C) Write phase-04-context-understanding.md describing environment, entrypoints, and tooling map.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-04-context-understanding.md
  phase-04-chaos-plan.md
  phase-04-scenarios.md
  phase-04-fault-injection-tooling.md
  phase-04-metrics-and-thresholds.md
  phase-04-determinism-comparator.md
  phase-04-results-run-1.md
  phase-04-results-run-2.md
  phase-04-fixes.md
  phase-04-regression-suite.md
  phase-04-score.md
  phase-04-summary.md
  artifacts\phase-04\scripts\
  artifacts\phase-04\run-1\{ws,kafka,redis,db,metrics,logs,fingerprints,screenshots}\
  artifacts\phase-04\run-2\{ws,kafka,redis,db,metrics,logs,fingerprints,screenshots}\
  artifacts\phase-04\diffs\
  artifacts\phase-04\charts\

INVARIANTS (MUST HOLD):
- zero stuck runs past max timeout
- zero orphan HITL decisions (pending without resolution)
- zero double execution of side-effect actions (same idempotency key)
- no missing terminal emits
- memory trend not linear-growth across suite duration
- Redis key counts do not explode unexpectedly; keys cleaned per policy
- Kafka/WS recover after induced failures and runs converge to correct terminal states
- suite hash matches across run-1 and run-2 (determinism)

IMPLEMENT TOOLING:
1) Chaos orchestrator script with deterministic seed and scenario config artifact
2) Service control helpers to restart Kafka and Redis
3) WS trace collector capturing all lifecycle events per run_id
4) Kafka collector: topic dumps + consumer lag snapshots
5) Redis snapshotter: key counts by prefix + run_id relevant keys
6) DB snapshotter: run/session rows to JSON
7) Metrics collector: process/container RSS/CPU
8) Fingerprint generator: per-run JSON fingerprints and suite hash
9) Comparator: diff run-1 vs run-2 and report mismatches

EXECUTION:
- Define thresholds and abort criteria in phase-04-metrics-and-thresholds.md
- Execute all scenarios once -> capture artifacts -> write results-run-1.md
- Execute all scenarios second time with same seed/config -> capture artifacts -> write results-run-2.md
- Compare suite hashes and per-run fingerprints -> write determinism-comparator.md and diffs
- If any failures: perform fix loop, add regression tests, re-run affected scenarios, update reports

SCORING:
Compute Chaos Survival Score (0–100) and apply No-Go caps for blockers and determinism failures.
Write phase-04-score.md and final phase-04-summary.md with recommendation.

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required files exist and contain evidence links. If anything is missing, generate it.
```

