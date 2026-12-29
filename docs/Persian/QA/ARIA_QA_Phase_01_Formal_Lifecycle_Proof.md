# ARIA QA — Phase 1: Formal Lifecycle Proof (V1, Enterprise-Strict)

**Goal:** Prove that ARIA’s lifecycle is **formally correct and deterministic**: no unpredictable paths, no silent terminal states, no missing emits, correct HITL pause/resume semantics, and deterministic boot behavior across restarts.

> ✅ Output of this phase is a **“Lifecycle Determinism Certificate”**.  
> ❌ If Phase 1 fails, **do not proceed** to later QA phases.

---

## 0) Scope & Non-Scope

### In Scope
- **Lifecycle state machine correctness** (all transitions; terminal reachability)
- **Event emission determinism** (WS / internal lifecycle events)
- **HITL pause/resume correctness** (checkpoint integrity; resume node correctness; reject irreversibility)
- **Boot determinism** (init milestone order; readiness ordering; 5 restart hash compare)
- **Evidence-driven** fixes + tests (unit/integration, deterministic)

### Out of Scope (Phase 1)
- Performance/load/stress
- Security hardening
- Deep MCP sandboxing
- Long-run leak detection (memory/connection)
- E2E Playwright UI journeys (later phases)

---

## 1) Hard Rules (STRICT)

These are **non-negotiable**:

1. **No vague statements** in reports. Every claim must have evidence: logs, hashes, traces, tests.
2. **No architecture redesign** unless:
   - a specific bug cannot be fixed otherwise, and
   - the report includes a short “why redesign is necessary” section, and
   - a minimal alternative was attempted and documented.
3. **All detected issues must be resolved** or explicitly marked as a **Phase Blocker** with severity and reproduction steps.
4. Every fix must include:
   - **Before/After** evidence
   - **Regression test** proving the bug cannot return
   - Link to exact files changed
5. **Determinism requirement:** tests must be deterministic; no flaky time sleeps without bounded logic.  
6. **No external network dependency** for tests unless explicitly allowed by the project policy.  
7. **All outputs must be written under**:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-01-context-understanding.md
    phase-01-state-machine-exhaustion.md
    phase-01-emit-determinism.md
    phase-01-resume-formal-correctness.md
    phase-01-boot-determinism.md
    phase-01-fixes.md
    phase-01-test-suite.md
    phase-01-certificate.md
    phase-01-summary.md
    artifacts/
      phase-01/
        boot/
        fingerprints/
        logs/
        diagrams/
        diffs/
```

> **Important:** Your report must be readable alone.  
Someone should understand **what happened**, **what was tested**, **what failed**, **what got fixed**, and **why we trust it now**.

---

## 3) Phase Preconditions (Mandatory Context Load)

Before starting any verification, Codex MUST:

1. Recursively read: `D:\Projects\WorkFinder\Docs\Persian\`
2. Read all reports in the repository root (e.g., `PHASE*_REPORT.md`, audits, sync reports)
3. Read existing QA outputs (if any): `Docs/Persian/QA/report/`
4. Build an internal model of:
   - Graph lifecycle
   - Brain/Hand separation
   - Redis state semantics
   - WS event semantics (session.started / assistant.message / hitl.pending / hitl.expired / session.ended)
   - Teacher/Judge presence (only for lifecycle coupling checks)
   - Deterministic replay assumptions

Then write:

✅ `Docs/Persian/QA/report/phase-01-context-understanding.md`

This file MUST include:
- Architecture summary (Brain/Eye/Hand + event fabric)
- Known historical lifecycle bugs (from past reports)
- Lifecycle invariants list (what must always be true)
- Which modules/files implement lifecycle transitions & emits (by path)

---

## 4) Definitions & Invariants (What we must prove)

### 4.1 Lifecycle Invariants (MUST HOLD)
1. **Exactly once start:** `count(session.started per run_id) == 1`
2. **Exactly once end:** `count(session.ended per run_id) == 1`
3. **No events after end:** no WS emit after `session.ended`
4. **Message before end:** at least one `assistant.message` must exist before end for respond-only flows (unless terminal failure path; then must emit error payload clearly).
5. **Terminal implies end:** Any terminal run state MUST have emitted `session.ended` with required fields.
6. **No early return bypass:** no code path exits a run before:
   - persisting final state
   - emitting terminal event
   - releasing locks/leases
7. **HITL pause correctness:** `hitl.pending` must create a deterministic checkpoint and safe pause.
8. **Resume correctness:** approve resumes the correct node; reject never resumes.
9. **Boot determinism:** init milestone order hash identical across 5 restarts under same config.

### 4.2 “Determinism Fingerprint” (Creative Add-on)
For each run, generate a **fingerprint**:
- ordered sequence of lifecycle events
- ordered sequence of state transitions
- normalized timestamps (or time-bucketed)
- key fields: run_id, correlation_id, action_id count, terminal_reason

If two runs of the same scenario produce different fingerprints → nondeterminism.

---

## 5) Verification Workstreams

## 5.1 State Machine Exhaustion

### Objective
Enumerate all states and transitions; prove every run reaches a terminal state without bypasses.

### Steps
1. Locate the canonical **state machine definition** (enums / dataclasses / schemas).
2. Identify:
   - terminal states set
   - valid transitions (including error/timeout)
3. **Static path audit**:
   - Find `return`/`raise` that can bypass emits
   - Verify all error paths emit terminal events
4. Build a transition table:

| From State | Trigger | To State | Emitted Events | Persisted Fields | Notes |
|---|---|---|---|---|---|

5. Generate a state diagram (Mermaid allowed) and store under:
   - `Docs/Persian/QA/report/artifacts/phase-01/diagrams/state-machine.mmd`
6. Add automated “exhaustion tests”:
   - property-like tests that simulate representative triggers and verify terminal reachability
   - negative tests for illegal transitions

### Output
✅ `phase-01-state-machine-exhaustion.md`  
Must include:
- enumerated states
- enumerated transitions
- unreachable paths (if any)
- early-return findings (if any)
- lifecycle coverage %

---

## 5.2 Emit Determinism (WS + Internal)

### Objective
Prove deterministic event emission ordering and exactly-once semantics.

### Steps
1. Enumerate all lifecycle WS events and required payload fields:
   - session.started
   - assistant.message
   - hitl.pending
   - hitl.expired
   - session.ended
2. For each event:
   - where emitted (file path)
   - ordering constraints
   - idempotency key (if exists) / dedupe mechanism
3. Implement / validate an **Event Collector** test harness:
   - start a run
   - capture emitted events (WS or internal bus)
   - assert invariants (exactly once; correct order)
4. Run these scenarios:
   - respond-only success
   - execution error
   - HITL approve
   - HITL reject
   - HITL expire (backend-enforced)
5. Produce “Event Sequence Snapshots”:
   - store serialized sequences under `artifacts/phase-01/fingerprints/`

### Output
✅ `phase-01-emit-determinism.md`  
Include:
- event contract table
- ordering proof
- duplicates/missing detection
- fingerprint results (per scenario)

---

## 5.3 Resume Formal Correctness (HITL)

### Objective
Prove pause checkpoint integrity, resume node correctness, and reject irreversibility.

### Steps
1. Identify checkpoint storage location:
   - Redis keys / DB fields / graph checkpoint id
2. Verify pause:
   - creates immutable checkpoint reference
   - run transitions to HITL_PENDING deterministically
   - emits `hitl.pending` with required fields
3. Verify approve:
   - idempotent approve endpoint
   - resumes the correct node
   - does not emit `session.ended` prematurely
4. Verify reject:
   - transitions to terminal rejected
   - emits `session.ended` with reason
   - cannot be resumed afterward
5. Race matrix (minimum set):
   - approve vs timeout
   - approve vs backend restart
   - reject vs WS reconnect
   - double-click approve
6. Add deterministic tests for all above.

### Output
✅ `phase-01-resume-formal-correctness.md`  
Include:
- checkpoint structure
- approve/reject correctness proof
- race matrix + mitigation status
- pass/fail per scenario

---

## 5.4 Boot Determinism (5-Restart Hash Proof)

### Objective
Prove boot sequence is deterministic under identical config.

### Design (Creative + High-Value)
Add a lightweight boot probe that logs canonical milestones:

**Milestones example**
1) env loaded  
2) config parsed  
3) redis connected  
4) kafka connected  
5) mcp readiness checked (if required at boot)  
6) warmup started  
7) warmup completed  
8) api ready (health endpoint returns ready)

### Steps
1. Add or enable a **Boot Milestone Logger** (minimal intrusive)
   - output: a JSON list of milestones with monotonic timestamps
2. Create a script:
   - restarts backend 5 times
   - captures milestone logs
   - computes a stable hash of milestone order (not absolute timing)
3. Compare hashes across runs:
   - identical order hash required
   - timing variance allowed but bounded (report p50/p95 boot time)

### Output
✅ `phase-01-boot-determinism.md`  
Include:
- milestone table
- 5-run hash comparison
- variance stats
- any nondeterminism root cause + fix

---

## 6) Mandatory Fix Policy

If any invariant fails:
- classify severity: **BLOCKER / HIGH / MEDIUM / LOW**
- add reproduction steps
- fix minimal root cause
- add regression test
- re-run affected suites
- update `phase-01-fixes.md`

### Output
✅ `phase-01-fixes.md` must include:
- Issue list with IDs (P1-001, P1-002, …)
- Before/After evidence
- Tests added
- Files changed
- Risk of change assessment

---

## 7) Test Suite Requirements

### Where to place tests
Prefer:
- `tests/unit/qa_phase1/`
- `tests/integration/qa_phase1/`

### Test principles
- deterministic: no random without seed; no time.sleep without reason
- fail-before-fix: document failing output
- pass-after-fix: attach passing output
- run time: keep bounded; separate slow tests with markers

### Output
✅ `phase-01-test-suite.md`  
Include:
- how to run
- test list
- pass/fail summary
- links to evidence artifacts

---

## 8) Lifecycle Determinism Certificate

Create:
✅ `phase-01-certificate.md`

It must contain:
- Invariants checklist (PASS/FAIL)
- Determinism fingerprint summary
- Boot determinism hash proof
- Blockers: none allowed
- Final signature block:

```
Certified By: Codex (QA Executor)
Reviewed By: <Your Name/Role>
Date:
Commit SHA:
Environment:
```

---

## 9) Final Summary

Create:
✅ `phase-01-summary.md`

Include:
- scores (0–100):
  - lifecycle correctness
  - emit determinism
  - resume correctness
  - boot determinism
- key risks remaining (should be “none” for Phase 1 pass)
- next phase dependency notes

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as the QA Owner for the ARIA project (repo root: D:\Projects\WorkFinder).
Your task is to execute ARIA QA Phase 1 — Formal Lifecycle Proof and produce a complete evidence-backed report set.

ABSOLUTE RULES (DO NOT VIOLATE):
1) Do not use vague language. Every claim must be backed by evidence: logs, hashes, traces, tests.
2) Do not redesign architecture unless absolutely necessary; prefer minimal, targeted fixes.
3) If any invariant fails, you MUST fix it, add regression tests, and re-run verification.
4) No external network dependency unless already required by the system; keep tests deterministic.
5) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\
6) Every fix must include: before/after evidence + tests + file list + reasoning.

PHASE 1 GOAL:
Formally prove ARIA has no unpredictable lifecycle paths:
- state machine exhaustion proof
- deterministic event emission (exactly once start/end; correct ordering)
- formal HITL pause/resume correctness
- boot determinism proof via 5 restart hash comparison

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Recursively read: D:\Projects\WorkFinder\Docs\Persian\
B) Read all reports in repo root (PHASE* reports, audits, doc sync reports, etc.).
C) Read all prior QA outputs under: Docs\Persian\QA\report\
D) Build internal model: graph lifecycle, Brain/Hand split, Redis state semantics, WS events, HITL, terminal semantics.
E) Write: Docs\Persian\QA\report\phase-01-context-understanding.md
   Must include: architecture summary, known historical lifecycle bugs, lifecycle invariants, and a list of code files responsible for transitions & emits.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-01-context-understanding.md
  phase-01-state-machine-exhaustion.md
  phase-01-emit-determinism.md
  phase-01-resume-formal-correctness.md
  phase-01-boot-determinism.md
  phase-01-fixes.md
  phase-01-test-suite.md
  phase-01-certificate.md
  phase-01-summary.md
  artifacts\phase-01\{boot,fingerprints,logs,diagrams,diffs}\

INVARIANTS TO PROVE (MUST PASS):
I1: count(session.started per run_id) == 1
I2: count(session.ended per run_id) == 1
I3: no event emitted after session.ended
I4: for respond-only success: assistant.message exists before session.ended
I5: any terminal state implies session.ended was emitted with required fields
I6: no early return path bypasses final persistence + terminal emit + lock release
I7: HITL pause creates deterministic checkpoint (recoverable)
I8: Approve resumes correct node, no premature session.ended
I9: Reject is irreversible; cannot resume after reject
I10: Boot milestone order hash identical across 5 restarts under identical config

WORKSTREAM A — STATE MACHINE EXHAUSTION:
1) Locate canonical state machine definitions (enums/schemas/models).
2) Enumerate states and transitions including error/timeout.
3) Static code audit: find returns/raises that can bypass emits; document with file paths.
4) Build transition table and a mermaid diagram saved under artifacts/phase-01/diagrams/.
5) Add tests that enforce terminal reachability and illegal transition rejection.
6) Write phase-01-state-machine-exhaustion.md with evidence and coverage %.

WORKSTREAM B — EMIT DETERMINISM:
1) Enumerate WS lifecycle events and required payload fields.
2) Identify emission sites (file paths).
3) Create an event collector harness to capture event sequences for scenarios:
   - respond-only success
   - execution error
   - HITL approve
   - HITL reject
   - HITL expire (backend enforced)
4) For each scenario, produce a normalized “fingerprint” JSON and store under artifacts/phase-01/fingerprints/.
5) Assert invariants I1–I5 and ordering constraints; fix if violated.
6) Write phase-01-emit-determinism.md with event contract table + sequence snapshots.

WORKSTREAM C — RESUME FORMAL CORRECTNESS (HITL):
1) Identify checkpoint storage (Redis/DB) and validate pause checkpoint integrity.
2) Validate approve path: idempotent, resumes correct node, no premature end.
3) Validate reject path: transitions to terminal rejected and cannot resume.
4) Create a minimal race matrix and tests:
   - approve vs timeout
   - double-click approve
   - reject vs ws reconnect
   - approve near timeout
5) Write phase-01-resume-formal-correctness.md with proof and test results.

WORKSTREAM D — BOOT DETERMINISM (5 restarts):
1) Implement or enable a boot milestone logger producing JSON milestone list.
2) Write a restart runner script (PowerShell or Python) to restart backend 5 times under same config.
3) Capture milestone logs each run into artifacts/phase-01/boot/.
4) Compute stable hash over milestone ORDER (ignore absolute time).
5) Prove hashes identical; report boot time variance (p50/p95).
6) Write phase-01-boot-determinism.md.

FIX POLICY:
- If any invariant fails, create issue ID (P1-###), reproduce, fix minimally, add regression tests.
- Document in phase-01-fixes.md with before/after evidence and files changed.
- Re-run relevant tests and re-generate fingerprints/hashes.

TEST SUITE:
- Add/extend tests under tests/unit/qa_phase1 and tests/integration/qa_phase1.
- Document how to run tests and results in phase-01-test-suite.md.

CERTIFICATION:
- If and only if ALL invariants pass, create phase-01-certificate.md with PASS checklist, fingerprint summary, boot hash proof, and signature block.
- Create phase-01-summary.md with scores and next-step notes.

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required report files exist, contain evidence, and reference the stored artifacts and test outputs. If anything is missing, generate it.
```

---

## 10) Mini “QA Operator Checklist” (Quick)
- [ ] Context understanding report exists
- [ ] Transition table + diagram produced
- [ ] Event contract table produced
- [ ] Fingerprints generated for 5 scenarios
- [ ] Boot milestones logged + 5-run hash identical
- [ ] All invariants PASS
- [ ] Fixes documented + tests added
- [ ] Certificate issued

---

### Notes
- This phase should be **surgical**: confirm invariants and close lifecycle gaps with minimal changes.
- Keep artifacts machine-readable (JSON) to enable later automation and regression gating.
