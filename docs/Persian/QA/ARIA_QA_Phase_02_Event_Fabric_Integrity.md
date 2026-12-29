# ARIA QA — Phase 2: Event Fabric Integrity (Kafka + WebSocket + Redis) (V1, Enterprise-Strict)

**Goal:** Prove ARIA’s **event fabric** is correct, consistent, and resilient: Kafka delivery semantics are safe (idempotency/retry), Redis state is durable and race-safe, WebSocket never silently drops/duplicates critical lifecycle events, and **cross-system state matches** (DB == Redis == WS-visible).

> ✅ Output of this phase is **“Event Fabric Consistency Proof”**.  
> ❌ If Phase 2 fails (BLOCKER/HIGH), stop and fix before any later QA phases.

---

## 0) Scope & Non-Scope

### In Scope
- Kafka producer/consumer reliability: idempotency, retry, dedupe, DLQ/quarantine integrity
- Redis correctness: orphan keys, TTL races, stuck HITL, restart persistence
- WebSocket correctness: no silent drop, replay integrity, duplicate/missing emits, reconnect safety
- Cross-system consistency: **DB state == Redis state == WS-visible state**
- Evidence-driven fixes + deterministic regression tests

### Out of Scope (Phase 2)
- Performance/load/stress at scale (belongs to Performance Phase)
- Deep security hardening (belongs to Security Phase)
- Full UI E2E journeys (belongs to E2E Phase)
- Model quality / Teacher/Judge correctness (belongs to Learning Phase)

---

## 1) Hard Rules (STRICT)

1. Every claim must be backed by evidence (topic dumps, logs, hashes, test outputs).
2. No vague language; no “seems fine”.
3. No architecture redesign unless strictly required and justified.
4. All findings must be classified: **BLOCKER / HIGH / MEDIUM / LOW**.
5. Any BLOCKER/HIGH must be fixed and regression-tested in this phase.
6. Tests must be deterministic; avoid arbitrary sleeps.
7. No external network dependency unless system already requires it.
8. All outputs must be written under:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-02-context-understanding.md
    phase-02-kafka-integrity.md
    phase-02-redis-integrity.md
    phase-02-ws-integrity.md
    phase-02-cross-system-consistency.md
    phase-02-fixes.md
    phase-02-test-suite.md
    phase-02-proof.md
    phase-02-summary.md
    artifacts/
      phase-02/
        kafka/
          configs/
          topic-dumps/
          lag/
          dlq/
        redis/
          key-snapshots/
          ttl/
          persistence/
        ws/
          event-traces/
          reconnect/
        consistency/
          run-snapshots/
          diffs/
        logs/
        diagrams/
        scripts/
```

> Reports must be readable alone: a reviewer can understand what was tested, what failed, what got fixed, and why it’s now trusted.

---

## 3) Phase Preconditions (Mandatory Context Load)

Before verifying anything, Codex MUST:

1. Recursively read: `D:\Projects\WorkFinder\Docs\Persian\`
2. Read all root reports (PHASE* reports, audits, sync reports).
3. Read existing QA outputs: `Docs/Persian/QA/report/`
4. Locate the canonical:
   - Kafka topics, schemas, envelopes, correlation IDs
   - Redis key taxonomy + TTL policy
   - WS event contract and replay logic
   - DB schema for run/session state (or equivalent persistence)

Then write:

✅ `Docs/Persian/QA/report/phase-02-context-understanding.md`

This file MUST include:
- Event topology diagram (Kafka topics + producers/consumers + DLQ/quarantine)
- Redis key taxonomy summary (prefixes, TTL categories, ownership)
- WS event contract summary (events + ordering + replay)
- “Source of truth” definition for run/session state (DB vs Redis)
- Known historical failures relevant to event fabric (duplicates, missing end, stuck HITL, replay bugs)

---

## 4) Definitions & Invariants (What we must prove)

### 4.1 Kafka Invariants (MUST HOLD)
K1. **Producer idempotency enabled** (or an equivalent deterministic dedupe mechanism exists).
K2. **Retry safety:** retries must not create duplicate side effects downstream.
K3. **No duplicate consumption side effects:** same event (idempotency key) processed at most once.
K4. **No ghost topic writes:** only allowed producers write to allowed topics; no stray emits.
K5. **Correlation integrity:** every event has stable `correlation_id`, `run_id`, and monotonic `sequence` (if defined).
K6. **DLQ/quarantine correctness:** poison messages routed deterministically with enriched context.

### 4.2 Redis Invariants (MUST HOLD)
R1. **No orphan keys** after run completion beyond retention policy.
R2. **No TTL race:** expiry must not break correctness (e.g., HITL pending cannot vanish silently).
R3. **No stuck HITL:** every pending decision must resolve (approve/reject/expire) deterministically.
R4. **Restart persistence correctness:** required state survives restart according to policy; volatile keys are safe-to-lose.

### 4.3 WebSocket Invariants (MUST HOLD)
W1. **No silent drop** of critical lifecycle events (start/message/hitl/end).
W2. **Replay integrity:** reconnect delivers accurate state and missing events in correct order.
W3. **No duplicate emit** (exactly-once semantics for terminal events).
W4. **No missing emit** (terminal states always visible).

### 4.4 Cross-System Consistency Invariant (MUST HOLD)
C1. For each `run_id`:
- **DB state == Redis state == WS-visible state**
- Terminal reason and timestamps must align (within allowed tolerance)
- Artifact references match across systems (if applicable)

---

## 5) Workstreams

## 5.1 Kafka Integrity Audit

### Objective
Prove Kafka delivery and processing semantics are safe under retry, restart, and burst.

### Steps
1. Identify:
   - producer configs (idempotence, acks, retries, linger, max.in.flight, delivery timeout)
   - consumer configs (auto commit vs manual, max.poll, backpressure)
2. Enumerate topics:
   - lifecycle topics
   - tool execution topics
   - HITL topics
   - teacher/judge topics (only for integrity and correlation)
   - DLQ/quarantine topics
3. Create “Kafka Evidence Pack”:
   - dump configs to `artifacts/phase-02/kafka/configs/`
   - dump topic metadata (partitions/replication/retention)
4. Tests / simulations (deterministic):
   - **Broker restart mid-run**: verify no duplicates and run completes correctly
   - **Producer retry injection**: simulate transient send failures
   - **Consumer crash + restart**: ensure idempotency prevents double side effects
   - **Burst test (bounded)**: send N events quickly; validate lag recovers and ordering holds (as specified)
   - **Poison message**: validate DLQ route with correlation context
5. Capture:
   - consumer lag snapshots (before/during/after)
   - event sequence dumps for a known scenario

### Outputs
✅ `phase-02-kafka-integrity.md`  
Include:
- Config tables and whether they meet invariants (K1–K6)
- Topic map + retention summary
- Test evidence (logs, dumps, lag)
- Any violations + fixes + regression tests

---

## 5.2 Redis Integrity Audit

### Objective
Prove Redis state is race-safe, non-orphaning, and restart-correct.

### Steps
1. Load Redis key taxonomy from contract files; confirm prefixes and TTL policies.
2. Snapshot keys at key lifecycle moments:
   - start
   - hitl.pending
   - approve/reject/expire
   - terminal
3. Orphan key detection:
   - After terminal, scan for keys that should be cleaned
   - Compare against allowed retention TTL
4. TTL race tests (bounded + deterministic):
   - artificially shorten TTL for a class of keys in test env
   - confirm system transitions safely and emits resolution events
5. Restart persistence tests:
   - restart Redis mid-run and mid-HITL
   - validate state restoration or safe failover semantics
6. Stuck HITL tests:
   - create HITL pending then disconnect client
   - verify timeout worker resolves it and state converges

### Outputs
✅ `phase-02-redis-integrity.md`  
Include:
- Key taxonomy summary table
- Orphan key report + evidence snapshots
- TTL race matrix + pass/fail
- Restart behavior proof + retest

---

## 5.3 WebSocket Integrity & Replay Audit

### Objective
Prove WS layer never drops or duplicates lifecycle events and reconnect replay is correct.

### Steps
1. Enumerate WS event contract:
   - required payload fields
   - ordering constraints
2. Build an automated “WS Trace Collector”:
   - capture all WS frames/events for a run
   - store JSON traces under `artifacts/phase-02/ws/event-traces/`
3. Scenarios (must run):
   - respond-only
   - HITL pending + approve
   - HITL pending + reject
   - HITL pending + expire
   - backend restart while client connected
   - client refresh mid-run
4. Assertions:
   - W1–W4 invariants
   - no event emitted after session.ended
   - replay sends last known state without duplicating “already-seen” events (or uses idempotency keys)
5. Failure injection:
   - drop WS connection mid-emit
   - delay WS consumer (simulate backpressure)
6. Produce “Replay Diffs”:
   - compare expected vs actual event sequences

### Outputs
✅ `phase-02-ws-integrity.md`  
Include:
- contract table
- event timeline per scenario
- replay correctness proofs
- duplicates/missing detection and fixes

---

## 5.4 Cross-System Consistency Proof (DB == Redis == WS)

### Objective
Prove the system’s “truth” is consistent across persistence, state cache, and UI-visible stream.

### Design (Creative Add-on): “Run Snapshot Triplet”
For each scenario run, capture a synchronized snapshot:

- **DB snapshot:** row(s) for run/session + terminal fields
- **Redis snapshot:** relevant keys/fields for run_id
- **WS snapshot:** event trace for the run

Store as:

```
artifacts/phase-02/consistency/run-snapshots/<run_id>/
  db.json
  redis.json
  ws.json
  diff.md
```

### Steps
1. Define mapping of fields across systems:
   - run_id, status/state, terminal_reason, started_at, ended_at, last_event_seq
2. Implement a “Consistency Comparator” script:
   - loads db.json, redis.json, ws.json
   - normalizes fields
   - emits a diff report
3. Run this for each scenario:
   - respond-only
   - HITL approve/reject/expire
   - error path
4. Assertion:
   - C1 must pass for every run

### Outputs
✅ `phase-02-cross-system-consistency.md`  
Include:
- mapping table
- snapshot methodology
- per-run diff results
- any inconsistencies + root causes + fixes

---

## 6) Mandatory Fix Policy

If any invariant fails:
- create issue IDs: P2-001, P2-002, …
- classify severity (BLOCKER/HIGH/MED/LOW)
- provide reproduction steps
- apply minimal fix
- add regression test
- re-run the affected suite(s)
- update `phase-02-fixes.md`

✅ `phase-02-fixes.md` must include:
- issue list + severity
- before/after evidence
- tests added
- files changed
- risk assessment (what could break)

---

## 7) Test Suite Requirements

### Placement
- `tests/unit/qa_phase2/`
- `tests/integration/qa_phase2/`

### Requirements
- deterministic, bounded runtime
- fail-before-fix evidence recorded
- pass-after-fix evidence recorded
- scripts committed under `artifacts/phase-02/scripts/` (or `scripts/qa/` if repo convention)

✅ Output:
- `phase-02-test-suite.md` with how-to-run, test list, and results.

---

## 8) Phase Output: Event Fabric Consistency Proof

Create:
✅ `phase-02-proof.md`

It must contain:
- Kafka invariants checklist (K1–K6)
- Redis invariants checklist (R1–R4)
- WS invariants checklist (W1–W4)
- Cross-system invariant checklist (C1)
- Link to evidence packs (topic dumps, key snapshots, ws traces, run snapshots)
- Blockers section (must be empty for PASS)

---

## 9) Final Summary

Create:
✅ `phase-02-summary.md`

Include:
- Scores (0–100):
  - Kafka integrity
  - Redis integrity
  - WS integrity
  - Cross-system consistency
- List of fixes (issue IDs)
- Remaining risks (should be none for PASS)
- Dependency notes for next phases

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as the QA Owner for the ARIA project (repo root: D:\Projects\WorkFinder).
Your task is to execute ARIA QA Phase 2 — Event Fabric Integrity (Kafka + WebSocket + Redis)
and produce a complete evidence-backed report set.

ABSOLUTE RULES (DO NOT VIOLATE):
1) No vague language. Every claim must be supported by evidence (configs, topic dumps, lag snapshots, Redis key snapshots, WS traces, DB rows).
2) No architecture redesign unless strictly necessary; prefer minimal targeted fixes.
3) BLOCKER/HIGH findings MUST be fixed and regression-tested in this phase.
4) Tests must be deterministic; do not rely on arbitrary sleeps.
5) Do not introduce new external network dependencies.
6) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\
7) Every fix must include before/after evidence + tests + files changed + reasoning.

PHASE 2 GOAL:
Prove the event fabric is correct and consistent:
- Kafka idempotency + retry safety + no duplicate consumption side effects + correlation integrity + DLQ correctness
- Redis no orphan keys + no TTL races + no stuck HITL + restart persistence correctness
- WebSocket no silent drop + replay integrity + no duplicate/missing emits
- Cross-system: DB state == Redis state == WS-visible state

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Recursively read: D:\Projects\WorkFinder\Docs\Persian\
B) Read all root reports (PHASE* reports, audits, sync reports, etc.)
C) Read existing QA outputs: Docs\Persian\QA\report\
D) Locate canonical Kafka topics/envelopes, Redis taxonomy/TTL policy, WS event contract/replay logic, and DB schema for runs/sessions.
E) Write: Docs\Persian\QA\report\phase-02-context-understanding.md
   Include: event topology diagram, redis taxonomy summary, ws contract summary, system source-of-truth definition, and known historical event-fabric failures.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-02-context-understanding.md
  phase-02-kafka-integrity.md
  phase-02-redis-integrity.md
  phase-02-ws-integrity.md
  phase-02-cross-system-consistency.md
  phase-02-fixes.md
  phase-02-test-suite.md
  phase-02-proof.md
  phase-02-summary.md
  artifacts\phase-02\kafka\{configs,topic-dumps,lag,dlq}\
  artifacts\phase-02\redis\{key-snapshots,ttl,persistence}\
  artifacts\phase-02\ws\{event-traces,reconnect}\
  artifacts\phase-02\consistency\{run-snapshots,diffs}\
  artifacts\phase-02\logs\
  artifacts\phase-02\diagrams\
  artifacts\phase-02\scripts\

INVARIANTS (MUST PASS):
Kafka:
K1 producer idempotency enabled OR deterministic dedupe exists.
K2 retry safety: retries cause no duplicate side effects.
K3 no duplicate consumption side effects for same idempotency key.
K4 no ghost topic writes (allowed producers/topics only).
K5 correlation integrity: events carry stable correlation_id/run_id; sequence monotonic if defined.
K6 DLQ/quarantine correctness with enriched context.

Redis:
R1 no orphan keys after run completion beyond retention policy.
R2 no TTL race causing silent corruption (HITL pending cannot vanish silently).
R3 no stuck HITL; every pending decision resolves deterministically.
R4 restart persistence correctness per policy (durable keys survive; volatile keys safe-to-lose).

WebSocket:
W1 no silent drop of critical lifecycle events.
W2 replay integrity: reconnect returns accurate state and missing events in correct order.
W3 no duplicate emits (especially terminal).
W4 no missing emits (terminal always visible).

Cross-system:
C1 For each run_id: DB state == Redis state == WS-visible state (status, terminal reason, timestamps within tolerance, artifact refs if any).

WORKSTREAM A — KAFKA INTEGRITY:
1) Dump producer/consumer configs; store under artifacts/phase-02/kafka/configs/.
2) Enumerate topics/retention/partitions; store under artifacts/phase-02/kafka/topic-dumps/.
3) Run deterministic simulations:
   - broker restart mid-run
   - producer retry injection
   - consumer crash + restart
   - bounded burst + lag recovery
   - poison message to DLQ/quarantine
4) Capture evidence: lag snapshots, event sequence dumps, logs.
5) Write phase-02-kafka-integrity.md with PASS/FAIL against K1–K6 and evidence.

WORKSTREAM B — REDIS INTEGRITY:
1) Load redis key taxonomy and TTL policy; snapshot keys at start/hitl/terminal.
2) Orphan key scan after terminal vs retention policy.
3) TTL race test (bounded) to ensure no silent corruption.
4) Restart redis mid-run and mid-HITL; verify restoration or safe failover semantics.
5) Prove no stuck HITL with disconnect + timeout worker resolution.
6) Write phase-02-redis-integrity.md with evidence and PASS/FAIL against R1–R4.

WORKSTREAM C — WS INTEGRITY + REPLAY:
1) Enumerate WS event contract and emission sites.
2) Implement WS trace collector capturing all events per run to JSON under artifacts/phase-02/ws/event-traces/.
3) Run scenarios: respond-only, HITL approve/reject/expire, backend restart, client refresh, ws disconnect chaos.
4) Assert W1–W4; create replay diffs; fix any missing/duplicate/silent drop.
5) Write phase-02-ws-integrity.md with evidence.

WORKSTREAM D — CROSS-SYSTEM CONSISTENCY:
1) For each scenario run, capture snapshot triplet:
   - DB rows => db.json
   - Redis keys => redis.json
   - WS events => ws.json
   Store under artifacts/phase-02/consistency/run-snapshots/<run_id>/.
2) Implement a consistency comparator script that normalizes and diffs the triplet; store diff.md.
3) Assert C1 for every run; fix mismatches and add regression tests.
4) Write phase-02-cross-system-consistency.md including mapping table and per-run diffs.

FIX POLICY:
- For any invariant failure, create issue IDs P2-001... with severity.
- Reproduce, fix minimally, add regression tests, re-run affected checks.
- Document in phase-02-fixes.md with before/after evidence, files changed, and risk notes.

TEST SUITE:
- Add tests under tests/unit/qa_phase2 and tests/integration/qa_phase2.
- Provide deterministic run instructions and results in phase-02-test-suite.md.

FINAL PROOF:
- Create phase-02-proof.md with checklists K1–K6, R1–R4, W1–W4, C1 and links to evidence artifacts.
- Create phase-02-summary.md with scores and final verdict.

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required report files exist, contain evidence, and reference stored artifacts and test outputs. If anything is missing, generate it.
```

---

## 10) Quick Operator Checklist (Minimal)
- [ ] Context understanding report exists (topology + taxonomy + contract)
- [ ] Kafka config + topic evidence pack captured
- [ ] Redis key snapshots + orphan scan produced
- [ ] WS traces captured for all scenarios
- [ ] Run snapshot triplets produced + diffed
- [ ] All invariants PASS
- [ ] Fixes documented + deterministic tests added
- [ ] “Event Fabric Consistency Proof” issued

---

## Notes / R&D Ideas (Optional but High-Value)
1. **Correlation-ID Linter:** a CI check that rejects events missing `correlation_id`, `run_id`, or required envelope fields.
2. **Event Order Fingerprints:** hash the normalized WS sequence + Kafka sequence; compare across reruns for nondeterminism.
3. **Redis Orphan Budget:** define “max orphan keys per run” = 0; enforce in CI on integration tests.
4. **Kafka Ownership Guard:** validate topic producers by service identity (prevent ghost writes).
5. **Consistency Comparator as a reusable tool:** later phases can reuse it for load tests and canary.

