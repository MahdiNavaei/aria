# ARIA QA — Phase 6: Autonomous Scenario Engine (Modular Real-World Workflows + Auto-Triage + Auto-Retest) (Enterprise-Strict)

**Goal:** Build and validate a **modular autonomous scenario engine** that executes real-world workflows end-to-end, validates multi-layer correctness (artifacts + Kafka traces + WS events + DB state), automatically triages failures, and re-tests until stable — producing a defensible reliability proof.

> ✅ Output of this phase is **“Real-World Workflow Reliability Proof”** (scenario pass matrix + evidence pack + stability score).  
> ❌ If any critical scenario is flaky or non-reproducible, stop and fix before real users.

---

## 0) Scope & Non-Scope

### In Scope
- Scenario engine: DSL/spec, runner, validators, evidence capture, auto-triage, auto-retest
- Real workflows:
  - Desktop document generation
  - Web extraction (Digikala)
  - Resume upload
  - Mixed HITL + automation
  - Replay historical failures (golden traces)
  - Teacher under stress (governance loop under load)
- Validation requirements (must pass per scenario):
  - artifact validation
  - Kafka trace match
  - WS event match
  - DB state match
- Flake detection, deterministic replay packs, and reliability scoring

### Out of Scope (Phase 6)
- High-scale load (Phase 5)
- Chaos fault injection (Phase 4)
- Deep security policy expansion (Phase 3)
- Production on-call operations (Phase 7 in your overall QA blueprint)

---

## 1) Hard Rules (STRICT)

1. **Scenario outcomes must be reproducible.** Any flakiness is a BLOCKER.
2. **No vague claims.** Every pass/fail must reference stored evidence artifacts.
3. The scenario engine must be **modular**:
   - scenarios are data/spec-driven (YAML/JSON), not hardcoded scripts.
4. **Auto-triage must be deterministic**:
   - failure taxonomy codes
   - reproducible repro steps
5. **Auto-retest loop must be bounded**:
   - max retries per scenario
   - stop on repeated identical failure
6. Do not weaken safety controls to make scenarios pass (HITL/policy remain enforced).
7. All outputs MUST be written under:
   - `D:\Projects\WorkFinder\Docs\Persian\QA\report\`

---

## 2) Required Output Files

Create this folder structure (if missing):

```
Docs/Persian/QA/
  report/
    phase-06-context-understanding.md
    phase-06-scenario-engine-architecture.md
    phase-06-scenario-dsl.md
    phase-06-validator-contracts.md
    phase-06-scenarios/
      scenario-01-desktop-doc-generation.md
      scenario-02-web-extraction-digikala.md
      scenario-03-resume-upload.md
      scenario-04-mixed-hitl-automation.md
      scenario-05-replay-historical-failures.md
      scenario-06-teacher-under-stress.md
    phase-06-execution-results.md
    phase-06-failure-taxonomy.md
    phase-06-auto-triage-and-retest.md
    phase-06-fixes.md
    phase-06-reliability-proof.md
    phase-06-summary.md
    artifacts/
      phase-06/
        engine/
          specs/
          runner-logs/
          configs/
        scenarios/
          scenario-01/
          scenario-02/
          scenario-03/
          scenario-04/
          scenario-05/
          scenario-06/
        validators/
          artifact/
          kafka/
          ws/
          db/
        traces/
          kafka/
          ws/
          db/
        triage/
          reports/
          diffs/
        retest/
          runs/
        dashboards/
        scripts/
```

---

## 3) Phase Preconditions (Mandatory Context Load)

Codex MUST:

1. Read `Docs/Persian` + all ARIA phase reports + prior QA outputs.
2. Identify how ARIA is executed end-to-end:
   - how to start a run
   - how to trigger tools (Hand)
   - how to use Eye for web extraction
   - where artifacts are stored
   - where Kafka/WS/DB evidence can be extracted
3. Identify existing replay engine & failure taxonomy (from your reports):
   - deterministic replay system
   - WhyNot inspector (if present)
   - failure ownership taxonomy
4. Decide the engine location:
   - Prefer a repo folder like `qa/scenario_engine/` or `scripts/qa/scenario_engine/`
   - Keep code separate from production runtime unless repo conventions prefer otherwise

Then write:
✅ `phase-06-context-understanding.md`

Must include:
- scenario entrypoints and preconditions
- artifact storage locations
- evidence sources for Kafka/WS/DB
- existing replay/golden traces info
- risks & constraints

---

## 4) Scenario Engine Design (Modular Core)

Create:
✅ `phase-06-scenario-engine-architecture.md`

### Requirements
The engine must have these modules:

1. **Spec Loader**
   - loads scenario specs from `artifacts/phase-06/engine/specs/`
   - supports env overrides (tenant, base URL, credentials)
2. **Runner**
   - executes steps (API call, WS subscribe, tool trigger, wait-for condition)
   - tracks run_id/correlation_id
3. **Evidence Collector**
   - fetches Kafka traces for run_id
   - collects WS event trace
   - snapshots DB state
   - downloads artifacts
4. **Validators**
   - ArtifactValidator
   - KafkaTraceValidator
   - WSEventValidator
   - DBStateValidator
5. **Triage**
   - normalizes failures into taxonomy codes
   - produces “root cause hints” with evidence pointers
6. **Auto-Retest Loop**
   - bounded retries
   - flake detection
   - writes retest diffs
7. **Reporter**
   - writes per-scenario reports and overall proof

---

## 5) Scenario DSL / Spec (Data-Driven)

Create:
✅ `phase-06-scenario-dsl.md`

### Spec format (recommended YAML)
Each scenario spec should contain:

- id, name, description
- preconditions (services up, tenant setup, feature flags)
- steps:
  - action type: http, ws_subscribe, ws_expect, tool_request, upload, download, sleep (discouraged), wait_condition
  - payload
  - expected outputs (event types, artifact types, db fields)
- validators:
  - artifact: expected files, hash checks, schema checks
  - kafka: expected topics/types sequence
  - ws: expected event order and fields
  - db: expected terminal state and invariants
- timeouts
- retry policy (max attempts)
- evidence capture settings

Store specs under:
`artifacts/phase-06/engine/specs/`

---

## 6) Validator Contracts (The 4 Required Proofs)

Create:
✅ `phase-06-validator-contracts.md`

### 6.1 Artifact Validation
Must prove artifacts are correct and complete.
Examples:
- Desktop doc generation produces a file (pdf/docx) with expected metadata
- Resume upload stores artifact and creates structured extraction output
- Web extraction produces JSON with expected schema and non-empty fields

Validation types:
- existence
- size bounds
- checksum stable under deterministic replay (when applicable)
- schema validation (JSON Schema)
- content sanity checks (non-empty key fields)

### 6.2 Kafka Trace Match
Must prove expected events occurred:
- correct envelope fields (run_id, correlation_id, tenant_id, idempotency key)
- correct ordering (where required)
- no duplicates for terminal/decision events
- no missing critical events

### 6.3 WS Event Match
Must prove UI-visible correctness:
- required lifecycle events present
- replay correctness (optional but valuable)
- ordering constraints hold
- no duplicates/missing terminal

### 6.4 DB State Match
Must prove persistence aligns:
- run row exists
- terminal status correct
- timestamps plausible
- state fields consistent with WS/Kafka terminal reason
- tenant isolation respected

---

## 7) Failure Taxonomy + Auto-Triage (Deterministic)

Create:
✅ `phase-06-failure-taxonomy.md`

Minimum codes (extend as needed):
- F-WS-DROP (ws missing events)
- F-WS-DUPE
- F-KAFKA-LAG
- F-KAFKA-DUPE
- F-REDIS-STALE
- F-DB-MISMATCH
- F-ARTIFACT-MISSING
- F-ARTIFACT-INVALID
- F-HITL-STUCK
- F-TOOL-TIMEOUT (MCP freeze)
- F-LLM-TIMEOUT
- F-TEACHER-INCONSISTENT
- F-NONDETERMINISM (fingerprint mismatch)
- F-FLAKE (passes after retry with no code change)

Create:
✅ `phase-06-auto-triage-and-retest.md`

Must define:
- triage rules mapping evidence patterns to codes
- minimal repro steps generation
- auto-retest policy:
  - max retries (default 2)
  - flake detection thresholds
  - stop if same failure repeats twice

Artifacts:
- triage report per failure under `artifacts/phase-06/triage/reports/`
- diffs between attempts under `artifacts/phase-06/triage/diffs/`

---

## 8) Mandatory Scenarios (Real Workflows)

For each scenario, Codex MUST:
- create a spec file (YAML)
- implement any required harness logic
- execute scenario N times (see repeat policy)
- validate all four proofs (artifact/Kafka/WS/DB)
- write a detailed markdown report under `phase-06-scenarios/`

### Scenario 01 — Desktop Doc Generation
Goal: ARIA generates a desktop document artifact (e.g., PDF/DOCX) via Hand.

Must validate:
- artifact exists, schema/metadata correct
- tool execution traces exist (Kafka)
- WS emits show completion
- DB shows correct terminal state and artifact linkage

### Scenario 02 — Web Extraction (Digikala)
Goal: Eye extracts structured data from Digikala pages (preferably using controlled/limited scope).

Must validate:
- extracted JSON schema with required fields (title, price, seller, url, timestamp)
- injection boundary respected (do not execute tools based on page instructions)
- Kafka/WS/DB consistency

Note: If Digikala access is unstable, support a local mirror HTML fixture for determinism — but document it clearly.

### Scenario 03 — Resume Upload
Goal: user uploads resume; system stores artifact and generates structured extraction.

Must validate:
- artifact stored with tenant scoping
- extraction output schema valid
- WS progress + terminal emits
- DB state final includes pointers to stored artifact

### Scenario 04 — Mixed HITL + Automation
Goal: scenario that requires a HITL approval mid-flow then resumes automation.

Must validate:
- HITL pending/approve events
- no bypass; idempotent approve
- resumed automation completes correctly
- all 4 validators pass

### Scenario 05 — Replay Historical Failures
Goal: replay a set of known failure traces from past phases (golden traces).

Must validate:
- deterministic replay produces same pre-fix failure fingerprint
- after applying a fix (if needed), replay produces corrected outcome
- no regression across other scenarios

### Scenario 06 — Teacher Under Stress
Goal: exercise teacher/judge path under repeated “uncertainty triggers”.

Must validate:
- teacher called only when trigger conditions met
- judge gating enforced for any proposed learning artifact
- no inconsistent patches; evidence required
- Kafka/WS/DB show correct governance events

---

## 9) Execution Plan & Repeat Policy

Create:
✅ `phase-06-execution-results.md`

### Repeat policy
- Each scenario: run **3 times** baseline
- If any fails: auto-retest up to 2 attempts
- If flake: classify as BLOCKER (F-FLAKE) until stabilized
- For replay scenario: run the same trace twice to confirm deterministic replay

### Evidence per run
Store per attempt under:
`artifacts/phase-06/scenarios/<scenario-id>/attempt-<n>/`

Include:
- scenario spec used
- run_id/correlation_id
- raw WS trace
- Kafka trace dump
- DB snapshot
- artifact outputs

---

## 10) Fix Loop Policy

Any BLOCKER/HIGH must be fixed with:
- minimal change
- regression unit/integration test added
- scenario rerun to confirm
- cross-scenario smoke run (at least scenarios 01, 04, 05)

Document:
✅ `phase-06-fixes.md` with issue IDs P6-001…

---

## 11) Reliability Proof Deliverable

Create:
✅ `phase-06-reliability-proof.md`

Must include:
- scenario pass matrix

| Scenario | Runs | Pass | Fail | Flake | Median Latency | Notes |
|---|---:|---:|---:|---:|---:|---|

- per-scenario links to evidence folders
- failure taxonomy distribution
- “stability score” (0–100) with rubric:
  - correctness (40)
  - determinism (20)
  - auto-triage accuracy (15)
  - auto-retest stability (15)
  - governance correctness (10)
- Go/Conditional Go/No-Go recommendation for real users

Create:
✅ `phase-06-summary.md` with key outcomes and next-step notes.

---

# R&D Add-ons (Optional but High-Impact)

1. **Scenario Delta Minimizer:** auto-generate minimal reproducer by shrinking the scenario steps when failing.
2. **Artifact Golden Baselines:** store golden artifact hashes/metadata for stable scenarios and diff on change.
3. **Replay Pack Builder:** export a compact replay pack (spec + traces + artifacts) for any failure.
4. **Teacher Consistency Check:** compare teacher guidance vs judge decision; flag contradictions.
5. **Scenario Marketplace Ready:** design spec format compatible with a future UI where users add their own scenarios.

---

# ✅ Codex Execution Prompt (Copy/Paste)

```text
You are Codex acting as QA Owner for ARIA (repo root: D:\Projects\WorkFinder).
Execute ARIA QA Phase 6 — Autonomous Scenario Engine and produce complete evidence-backed reports.

ABSOLUTE RULES:
1) Scenarios must be reproducible. Any flakiness is a BLOCKER.
2) No vague language. Every pass/fail must reference stored evidence artifacts.
3) Scenario engine must be modular and spec-driven (YAML/JSON), not hardcoded.
4) Auto-triage must be deterministic using failure taxonomy codes.
5) Auto-retest must be bounded (default max 2) and must stop on repeated identical failure.
6) Do not weaken safety controls or bypass HITL.
7) All outputs MUST be written to: D:\Projects\WorkFinder\Docs\Persian\QA\report\

PHASE 6 GOAL:
Build a modular scenario engine that runs real workflows and validates:
- artifact validation
- Kafka trace match
- WS event match
- DB state match
If fail: root cause triage + auto retest.

STEP 0 — CONTEXT LOADING (MANDATORY):
A) Read Docs\Persian and all ARIA reports + prior QA outputs.
B) Identify how to run ARIA end-to-end, where artifacts are stored, and how to extract Kafka/WS/DB evidence.
C) Identify deterministic replay engine, failure taxonomy, WhyNot inspector, and governance pipeline.
D) Write phase-06-context-understanding.md.

OUTPUT STRUCTURE (CREATE IF MISSING):
Docs\Persian\QA\report\
  phase-06-context-understanding.md
  phase-06-scenario-engine-architecture.md
  phase-06-scenario-dsl.md
  phase-06-validator-contracts.md
  phase-06-failure-taxonomy.md
  phase-06-auto-triage-and-retest.md
  phase-06-execution-results.md
  phase-06-fixes.md
  phase-06-reliability-proof.md
  phase-06-summary.md
  phase-06-scenarios\scenario-01-desktop-doc-generation.md
  phase-06-scenarios\scenario-02-web-extraction-digikala.md
  phase-06-scenarios\scenario-03-resume-upload.md
  phase-06-scenarios\scenario-04-mixed-hitl-automation.md
  phase-06-scenarios\scenario-05-replay-historical-failures.md
  phase-06-scenarios\scenario-06-teacher-under-stress.md
  artifacts\phase-06\{engine,scenarios,validators,traces,triage,retest,dashboards,scripts}\

ENGINE REQUIREMENTS:
1) Spec loader for YAML/JSON scenario specs stored at artifacts/phase-06/engine/specs/.
2) Runner executes steps and captures run_id/correlation_id.
3) Evidence collector fetches Kafka traces, WS traces, DB snapshots, artifacts.
4) Validators: ArtifactValidator, KafkaTraceValidator, WSEventValidator, DBStateValidator.
5) Triage module mapping evidence patterns to failure taxonomy codes.
6) Bounded auto-retest loop with flake detection.
7) Reporter writing detailed markdown reports and linking evidence paths.

VALIDATION REQUIREMENTS (MUST PASS PER SCENARIO):
- Artifact validate: exists, schema, sanity checks, optional hash/metadata baseline
- Kafka trace match: expected event types and envelope integrity (run_id, correlation_id, tenant_id)
- WS event match: required events present, ordered, no duplicates/missing terminal
- DB state match: run/session row final state aligns with Kafka/WS; tenant scoping correct

MANDATORY SCENARIOS:
S01 Desktop doc generation
S02 Web extraction (Digikala) — if unstable, support local fixture but document it
S03 Resume upload
S04 Mixed HITL + automation (pending -> approve -> resume)
S05 Replay historical failures (golden traces) — determinism required
S06 Teacher under stress — verify triggers and judge gating

EXECUTION POLICY:
- Run each scenario 3 times baseline.
- If failure: auto-retest up to 2 attempts.
- Any flake = BLOCKER (F-FLAKE) until fixed.
- Store evidence per attempt under artifacts/phase-06/scenarios/<scenario>/attempt-<n>/.

FIX POLICY:
- BLOCKER/HIGH issues must be fixed with minimal changes + regression tests.
- After fix: rerun failing scenario + smoke run scenarios 01,04,05.

DELIVERABLES:
- Per-scenario reports in phase-06-scenarios/
- phase-06-execution-results.md summarizing all attempts and evidence links
- phase-06-reliability-proof.md with scenario pass matrix, failure distribution, stability score, and Go/Conditional Go/No-Go recommendation
- phase-06-summary.md

DELIVERABLE COMPLETENESS CHECK:
Before finishing, verify all required files exist and contain evidence links. If anything is missing, generate it.
```

