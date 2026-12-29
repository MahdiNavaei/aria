# ARIA QA — Phase 5: Performance Envelope Validation (SLO Budgets + Load + Soak + Variance) (Enterprise-Strict)

**Goal:** Define and validate ARIA’s **performance envelope** — the safe operating boundaries for latency, throughput, and resource stability. This is not “just load testing”: we prove **SLO budgets**, identify breakpoints, and produce a reproducible benchmark pack.

> ✅ Output of this phase is **“Performance Envelope Boundaries”** (budgets + measured envelope + breakpoints + recommendations).  
> ❌ If budgets are not met in baseline conditions, stop and fix before rolling to real users.

---

## 0) Scope & Non-Scope

### In Scope
- Latency budgets and percentiles (p50/p95/p99) for key flows
- WS latency measurement and event delivery latency
- Concurrency tests: 10 and 50
- Soak test: 20 minutes
- LLM variance tracking (latency + error rates + timeouts)
- Kafka backlog simulation and recovery
- Resource stability: memory slope, CPU saturation, FD/process stability (if available)
- Evidence-driven tuning and regression tests

### Out of Scope (Phase 5)
- Chaos/fault injection (covered in Phase 4)
- Deep security hardening (covered in Phase 3)
- UX redesign (except performance UX indicators like loading states)
- Multi-hour endurance (separate “Extended Soak” phase if needed)

---

## 1) Hard Rules (STRICT)

1. No vague claims. Every metric must have raw evidence and computed stats.
2. Tests must be reproducible: fixed configs, documented hardware/env, stable seeds if applicable.
3. Do not optimize by disabling safety controls (HITL, policy checks, logging).
4. Do not hide failures by inflating timeouts; timeouts must reflect real user expectations.
5. Any performance “fix” must include a regression benchmark re-run.
6. All outputs MUST be written under:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-05-context-understanding.md
    phase-05-budgets-and-slos.md
    phase-05-benchmark-design.md
    phase-05-load-10-concurrency.md
    phase-05-load-50-concurrency.md
    phase-05-soak-20min.md
    phase-05-ws-latency.md
    phase-05-llm-variance.md
    phase-05-kafka-backlog.md
    phase-05-breakpoints-and-envelope.md
    phase-05-fixes.md
    phase-05-retest.md
    phase-05-boundaries.md
    phase-05-summary.md
    artifacts/
      phase-05/
        configs/
        scripts/
        datasets/
        run-10/
          raw/
          metrics/
          traces/
          logs/
          ws/
          kafka/
          redis/
        run-50/
          raw/
          metrics/
          traces/
          logs/
          ws/
          kafka/
          redis/
        soak-20min/
          raw/
          metrics/
          traces/
          logs/
        backlog/
          raw/
          metrics/
          lag/
        charts/
        diffs/
```

---

## 3) Phase Preconditions (Mandatory Context Load)

Codex MUST:

1. Read `Docs/Persian` reports and prior QA outputs.
2. Identify:
   - entrypoints to trigger runs (API endpoints, scripts)
   - how to capture app metrics (Prometheus/OpenTelemetry logs if present)
   - where WS events are emitted and how to timestamp them
   - how LLM calls are made and how to instrument latency
   - Kafka consumer groups and lag measurement method
3. Decide on a **benchmark environment**:
   - local docker stack or staging
   - document hardware (CPU/RAM), OS, docker limits

Then write:
✅ `phase-05-context-understanding.md`

Must include:
- test environment and limitations
- how to run benchmarks (single command entrypoint)
- instrumentation map (where timestamps come from)

---

## 4) Budgets & SLOs (Given + Operationalized)

Create:
✅ `phase-05-budgets-and-slos.md`

### Budget targets (baseline)
- **Respond-only** end-to-end: **< 5s**
- **HITL resume** end-to-end: **< 3s**
- **WS event latency**: **< 200ms** (server emit → client receipt)
- **Tail discipline:** **p99 ≤ 2 × p95**
- **Memory slope:** approximately flat (no linear growth over test duration)
- **CPU saturation:** **< 80%** sustained during load

### Define exactly what each means
For each budget define:
- start timestamp
- end timestamp
- what counts as success
- allowed exclusions (e.g., external website calls must be mocked unless explicitly included)

Example:
- Respond-only latency = API request accepted → WS `assistant.message` visible + terminal `session.ended` emitted.

---

## 5) Benchmark Design (Envelope Thinking)

Create:
✅ `phase-05-benchmark-design.md`

### Required principles
- **Representative flows only** (avoid mixing too many task types)
- **Controlled inputs**: fixed prompt set; fixed HITL decision schedule
- **Isolation**: stable environment, minimal background processes
- **Warmup**:
  - 5 warmup runs not counted in stats
- **Runs count**:
  - minimum 100 respond-only requests per concurrency tier if feasible
- **Results**:
  - report p50/p95/p99 and error rate; include raw data CSV/JSON

### Creative Add-on: “Envelope Ladder”
Rather than only 10 and 50 concurrency, optionally run a ladder:
- 1, 5, 10, 20, 35, 50
Stop at first breakpoint where budgets fail.

---

## 6) Measurement Tooling (What must be built)

All tooling should live under:
`artifacts/phase-05/scripts/`

Codex MUST implement or wire up:

1. **Load Generator**
   - sends requests with controlled prompts
   - supports concurrency parameter
   - records request timestamps, run_id, correlation_id
2. **WS Latency Probe**
   - opens WS connection
   - timestamps message receipt
   - correlates to server emit timestamp if included; else infer via server logs (must document method)
3. **Metrics Collector**
   - polls CPU/RAM (docker stats / psutil)
   - collects app metrics endpoints if present
4. **LLM Latency Tracer**
   - capture per-call latency, timeouts, error types
   - bucket by model/provider if relevant
5. **Kafka Lag Monitor**
   - record consumer lag over time
   - ability to simulate backlog by pausing consumers or producing bursts
6. **Stats Aggregator**
   - compute p50/p95/p99, error rate, p99/p95 ratio
   - outputs CSV + markdown summary
7. **Report Assembler**
   - produces the per-run markdown reports with links to raw artifacts

---

## 7) Execution Workstreams

## 7.1 Load Test — 10 Concurrency

Run:
- Concurrency = 10
- Workload mix:
  - 80% respond-only
  - 20% HITL resume flow (pre-created HITL pending items) or “HITL-required flows” if harness supports
- Duration: enough to collect stable percentiles (target ≥ 100 requests)

Capture:
- raw timings per request
- WS latency samples
- CPU/RAM trend
- Kafka lag trend
- error rate + error taxonomy

Write:
✅ `phase-05-load-10-concurrency.md`

---

## 7.2 Load Test — 50 Concurrency

Run:
- Concurrency = 50
- Same workload definition
- Duration: target ≥ 200 requests if feasible (or document limitation)

Capture same evidence.

Write:
✅ `phase-05-load-50-concurrency.md`

---

## 7.3 Soak Test — 20 Minutes

Run:
- steady concurrency (recommend 10 or 20 depending on capacity)
- duration: 20 minutes
- controlled prompt set

Objective:
- memory slope flat
- no degradation over time
- no file descriptor/process leaks (if measurable)

Write:
✅ `phase-05-soak-20min.md`

---

## 7.4 WS Latency Validation

Write:
✅ `phase-05-ws-latency.md`

Must include:
- measurement method details (server emit timestamp vs client receipt)
- distributions (p50/p95/p99)
- budget evaluation (<200ms)
- reconnect impact (optional mini-test)

---

## 7.5 LLM Variance Tracking

Write:
✅ `phase-05-llm-variance.md`

Must include:
- per-call latency distributions
- timeouts and error categories
- variance across the run window
- correlation with tail latencies and budget failures
- recommendation: caching, batching, timeout tuning, fallback model routing (if supported)

---

## 7.6 Kafka Backlog Simulation & Recovery

Create:
✅ `phase-05-kafka-backlog.md`

Simulations (choose safe options available in repo):
- pause consumer group for N seconds then resume
- produce burst of events artificially
- induce slow processing (config) temporarily

Measure:
- lag growth and recovery time
- impact on WS delivery latency
- impact on run completion
- backlog drain behavior and ordering guarantees (as specified)

---

## 8) Breakpoints & Envelope Boundaries

Create:
✅ `phase-05-breakpoints-and-envelope.md`

Must include:
- envelope summary table:

| Concurrency | Respond-only p95 | Respond-only p99 | HITL resume p95 | WS p95 | CPU max | Mem slope | Error % | Budget Pass? |
|---:|---:|---:|---:|---:|---:|---:|---:|:--:|

- identify first point budgets fail (breakpoint)
- explain root causes and recommended mitigations:
  - queueing contention
  - Kafka lag
  - WS backpressure
  - Redis hot keys
  - DB bottlenecks
  - LLM latency spikes

---

## 9) Fix & Retest Policy

If budgets fail at baseline conditions (concurrency 10):
- treat as **BLOCKER**
- fix minimally and re-run baseline suite

If only fail at 50:
- classify severity depending on target production requirements
- propose capacity plan or throttling/queueing strategy

Document:
✅ `phase-05-fixes.md` and ✅ `phase-05-retest.md`

Each fix must include:
- before/after metrics
- config diffs
- risk analysis

---

## 10) Final Deliverable — Performance Envelope Boundaries

Create:
✅ `phase-05-boundaries.md`

It must contain:
- the budgets (targets)
- measured envelope (what the system can safely handle)
- breakpoints (where it fails)
- recommendations (tuning, capacity, throttling, architectural follow-ups)
- “Go / Conditional Go / No-Go” decision for real user exposure

---

## 11) Final Summary

Create:
✅ `phase-05-summary.md`

Include:
- pass/fail against each budget target
- envelope table and score
- fixes applied
- final recommendation

---

# R&D Add-ons (Optional but High-Value)

1. **Latency Budget “SLO Guard” in CI:** a mini perf suite (1–5 concurrency) that runs on PRs with strict thresholds.
2. **Tail Amplification Detector:** automatically flags when p99/p95 ratio exceeds 2 and correlates to LLM or Kafka lag.
3. **Workload Replay Packs:** save request/response traces to replay later after changes.
4. **Adaptive Rate Limiting Proposal:** if concurrency 50 fails, propose a token-bucket per tenant.
5. **WS Backpressure Telemetry:** measure WS send queue length if possible.

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as QA Owner for ARIA (repo root: D:\Projects\WorkFinder).
Execute ARIA QA Phase 5 — Performance Envelope Validation and produce complete evidence-backed reports.

ABSOLUTE RULES:
1) No vague language. Every metric must have raw evidence and computed stats (p50/p95/p99, error rate).
2) Tests must be reproducible: document environment, config, commit SHA, and scripts used.
3) Do not disable safety controls to improve performance numbers.
4) Do not hide failures by inflating timeouts.
5) Any performance fix must be validated with retest and before/after comparisons.
6) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\

BUDGET TARGETS (BASELINE):
- respond-only end-to-end < 5s
- HITL resume end-to-end < 3s
- WS latency < 200ms (server emit -> client receipt)
- p99 <= 2x p95
- memory slope ~ flat
- CPU saturation < 80% sustained

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Read Docs\Persian reports and prior QA outputs.
B) Identify how to trigger runs, capture WS events, measure app/infra metrics, measure LLM latency, and measure Kafka lag.
C) Choose test environment (local docker or staging) and document CPU/RAM/OS and docker limits.
D) Write phase-05-context-understanding.md with instrumentation map and benchmark entrypoints.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-05-context-understanding.md
  phase-05-budgets-and-slos.md
  phase-05-benchmark-design.md
  phase-05-load-10-concurrency.md
  phase-05-load-50-concurrency.md
  phase-05-soak-20min.md
  phase-05-ws-latency.md
  phase-05-llm-variance.md
  phase-05-kafka-backlog.md
  phase-05-breakpoints-and-envelope.md
  phase-05-fixes.md
  phase-05-retest.md
  phase-05-boundaries.md
  phase-05-summary.md
  artifacts\phase-05\{configs,scripts,datasets,run-10,run-50,soak-20min,backlog,charts,diffs}\

IMPLEMENT TOOLING (MINIMAL):
1) Load generator supporting concurrency and fixed prompt set; record timings and run_ids.
2) WS latency probe; record receipt timestamps and correlate to server emit if available.
3) Metrics collector (cpu/mem) and app metrics if available.
4) LLM latency tracer with error taxonomy.
5) Kafka lag monitor + backlog simulation method.
6) Stats aggregator computing p50/p95/p99, error rate, p99/p95 ratio; write CSV/JSON and markdown summaries.

EXECUTION:
1) Define budgets precisely and measurement methodology in phase-05-budgets-and-slos.md.
2) Design benchmark workload and warmup procedure in phase-05-benchmark-design.md.
3) Run 10 concurrency benchmark; capture artifacts; write phase-05-load-10-concurrency.md.
4) Run 50 concurrency benchmark; capture artifacts; write phase-05-load-50-concurrency.md.
5) Run 20-minute soak; capture resource trends; write phase-05-soak-20min.md.
6) Produce WS latency report phase-05-ws-latency.md with distributions and budget evaluation.
7) Produce LLM variance report phase-05-llm-variance.md.
8) Simulate Kafka backlog; measure lag growth/recovery and effects; write phase-05-kafka-backlog.md.
9) Identify breakpoints and envelope boundaries; write phase-05-breakpoints-and-envelope.md.
10) If any baseline budgets fail (especially at concurrency 10), fix minimally, retest, and write phase-05-fixes.md and phase-05-retest.md.
11) Create final deliverable phase-05-boundaries.md with Go/Conditional Go/No-Go decision and recommendations.
12) Create phase-05-summary.md with pass/fail and final envelope table.

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required files exist and contain evidence links and raw artifacts references. If anything is missing, generate it.
```

