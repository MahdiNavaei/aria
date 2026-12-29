# ARIA Learning Architecture Audit and Phase 73.4 Design Recommendations

**Audit date:** 2026-06-06  
**Repository baseline:** Checkpoint `[73.3] Human-Operated Restart-Resume With Live Shadow Ledger Runbook Ready`  
**Audit scope:** Memory, event sourcing, execution evidence, action/outcome ledgers, HITL, replay, adaptive planning, Teacher/Judge artifacts, QLoRA candidate data, retention, decay, expiry, and deletion  
**Assessment type:** Static repository and artifact audit plus focused unit verification; no live task, HITL approval, browser execution, policy mutation, model training, or external data mutation

## Assumptions

1. The repository and its current local artifacts are the source of truth. A configured feature is not treated as active unless a runtime call path was found.
2. "Existing" means implemented and covered by tests or durable artifacts. It does not imply production wiring.
3. "Partial" means the schema, component, or local behavior exists, but orchestration, durability, lifecycle enforcement, or live proof is incomplete.
4. "Missing" means no implementation was found for the claimed behavior, even if a policy file declares the desired behavior.
5. Phase 73.3 has prepared, but has not completed, a fresh human-operated live shadow-ledger proof. This report does not upgrade that status.
6. Counts in this report describe the files and databases present during this audit. They are not service-level production metrics.
7. Public-system comparisons are architecture lessons, not claims of behavioral equivalence.

## Executive Assessment

ARIA has a broad learning substrate, but not a single production-grade learning control plane.
The repository contains:

- durable event envelopes, Kafka topic contracts, evidence bundles, immutable traces, a SQLite learning metadata index, and a Phase 73 action/outcome shadow ledger;
- working, episodic, semantic, lesson, user-feedback, Teacher/Judge, adaptive-policy, skill-library, and QLoRA data paths;
- explicit HITL records and fail-closed approval handling;
- governance models for candidate validation, confidence, decay, promotion, rollback, and retention.

The strongest currently proven layer is **auditability**: actions, outcomes, evidence references, HITL metadata, execution traces, and governed artifacts can be recorded and independently checked.

The weakest layer is **closed-loop admission and lifecycle enforcement**:

- the generic event-driven learning engine is not wired into API startup;
- adaptive policy and skill state is primarily task-local;
- retention and expiry are mostly declarative;
- lesson deduplication is not stable;
- replay is a scaffold rather than a deterministic re-execution engine;
- QLoRA input assembly lacks a complete provenance, consent, retention, and leakage-control manifest;
- a background QLoRA worker is configured to auto-start in the development launcher unless explicitly disabled.

ARIA therefore supports **evidence-backed advisory learning experiments**, but it should not yet be described as an autonomous or continuously self-improving agent.

### Capability Status

| Capability | Status | Production-readiness assessment |
|---|---|---|
| Kafka event contracts and envelopes | Existing | Strong schema and correlation metadata; runtime dedupe has process-local elements |
| Working memory | Existing | Redis-backed TTL and bounded list; fallback path does not enforce TTL |
| Episodic memory | Partial | Store/search exists; ordinary Brain cleanup may bypass episode creation |
| Semantic memory | Partial | Mem0/Qdrant and file-backed objects exist; admission and expiry are not consistently enforced |
| Runtime lessons | Existing with defects | File, Redis, Qdrant retrieval exists; IDs are timestamp-sensitive and file append is not deduplicated |
| Negative failure memory | Artifact exists, writer not located | QLoRA consumes it, but the current producer path was not found |
| Generic LearningEngine | Partial/unwired | Extractors and learners exist; only integration-test startup was found |
| Planner policy learning, Phase 51 | Active but task-local | Default runtime preference enables it; learned state is not a durable cross-run policy store |
| Skill library, Phase 52 | Active but task-local | Candidate extraction/ranking exists; registry is held in task `memory_context` |
| Learning fusion, Phase 53 | Active advisory | Default is `rank_only`; guarded application requires a stronger mode |
| Teacher/Judge learning artifacts | Existing | Deterministic artifacts and promotion gates exist; runtime default Judge is a permissive stub |
| Evidence bundles and learning index | Existing | Strong artifact hashing and metadata linkage; core manifest files are not all covered by an outer digest |
| HITL persistence and audit | Existing | Redis state, CAS transitions, events, nonce consumption, and fail-closed behavior exist |
| Action/outcome shadow ledger | Existing, audit-only | Runtime hooks and verifier exist; fresh human live proof remains pending |
| Deterministic replay | Partial/scaffold | Trace loading and mock interfaces exist; replay does not re-run the real decision path |
| Knowledge decay/forgetting/relearning | Partial | Models and tests exist; no durable scheduler/repository integration was found |
| Governed artifact retention | Policy-only | Tier policy is validated during promotion; no enforcement worker was found |
| QLoRA dataset construction | Existing with governance gaps | Multi-source curation and balancing exist; complete lineage, deletion, retention, and split controls do not |
| QLoRA training/promotion | Partial | Run registry, evaluation gates, and deployer exist; no promoted current run and stale paths are present |

## Current Architecture & Components

### 1. Event and Execution Foundation

| Component | Purpose | Key files | Persistence/status |
|---|---|---|---|
| Event envelope | Correlates events across run, session, trace, operation, step, causation, and idempotency boundaries | [`src/aria/core/events/envelope_contract.py`](src/aria/core/events/envelope_contract.py) | Serialized event payload with deterministic hash fields |
| Kafka event bus | Publishes validated/redacted events and consumes through reliability wrappers | [`src/aria/adapters/kafka/event_bus.py`](src/aria/adapters/kafka/event_bus.py), [`src/aria/adapters/kafka/consumer.py`](src/aria/adapters/kafka/consumer.py), [`src/aria/events/bus/factory.py`](src/aria/events/bus/factory.py) | Kafka/Redpanda; some publisher duplicate tracking is process-local |
| Topic contracts | Defines learning-relevant streams and nominal retention | [`contracts/kafka/topics.yml`](contracts/kafka/topics.yml), [`config/event_bus.yaml`](config/event_bus.yaml) | Broker policy if deployed as configured |
| Reliability state | Idempotency, retry, DLQ, and quarantine support | [`src/aria/core/reliability/`](src/aria/core/reliability/) | Redis plus Kafka topics |
| Execution trace | Captures observations, steps, retries, human feedback, selected skills/policies, and content hashes | [`src/aria/core/artifacts/schemas/trace.py`](src/aria/core/artifacts/schemas/trace.py), [`src/aria/core/learning/trace_store.py`](src/aria/core/learning/trace_store.py) | Immutable JSON artifacts and trace index |

The event envelope contains the identity fields needed for a canonical learning record:

```json
{
  "event_id": "...",
  "event_key": "...",
  "run_id": "...",
  "session_id": "...",
  "trace_id": "...",
  "correlation_id": "...",
  "causation_id": "...",
  "operation_id": "...",
  "step_id": "...",
  "idempotency_key": "...",
  "producer": "...",
  "payload": {},
  "metadata": {}
}
```

The missing step is a durable, unique learning-admission record that consistently carries these identifiers from raw event through memory, candidate, training sample, and promoted artifact.

### 2. Memory Plane

| Memory type | Role | Key files | Current behavior |
|---|---|---|---|
| Working memory | Run-scoped observations, actions, human inputs, and context | [`src/aria/core/memory/working.py`](src/aria/core/memory/working.py), [`src/aria/core/memory/manager.py`](src/aria/core/memory/manager.py) | Redis list with TTL and size bound; local fallback is not TTL-enforcing |
| Episodic memory | Completed run experiences and outcome-filtered retrieval | [`src/aria/core/memory/episodic.py`](src/aria/core/memory/episodic.py) | Mem0-backed add/search; configured 90-day retention is not enforced in this class |
| Semantic memory | Skills, policies, UI references, and durable knowledge | [`src/aria/core/memory/semantic.py`](src/aria/core/memory/semantic.py) | Mem0/Qdrant plus JSON files; no unified admission or expiry executor |
| Context builder | Selects working, episodic, skill, policy, and knowledge context for planning | [`src/aria/core/memory/context_assembler.py`](src/aria/core/memory/context_assembler.py), [`src/aria/core/memory/manager.py`](src/aria/core/memory/manager.py) | Deterministic budgeted assembly |
| Consolidation | Intended promotion from working memory to episodes/patterns | [`src/aria/core/memory/consolidation.py`](src/aria/core/memory/consolidation.py) | Worker implementation exists, but production startup was not found |
| User context | User preferences, history, session state, and feedback | [`src/aria/core/user_context/`](src/aria/core/user_context/) | File-backed history with a callable 90-day cleanup; no global scheduler was identified |

`MemoryManager` scopes storage by tenant, user, run, and agent. The planner can retrieve:

- current working context;
- episodic memories similar to the goal;
- semantic skills and policies;
- other knowledge within a deterministic context budget.

Write-path coverage is weaker than read-path coverage. Repository search found explicit use of `save_experience()` in the job-apply plugin and tests, but broad runtime use of `record_action()` and `record_human_input()` was not found. The Brain cleanup path clears run memory directly; it does not consistently call `MemoryManager.end_session()`, which is the method that persists an episode before clearing.

The consolidation worker has two correctness risks:

1. aged working-memory items are promoted with outcome `"success"` without demonstrating that the source record was successful;
2. pattern extraction prepares an extractor reference but does not invoke it, and its metadata expectations differ from `save_experience()` output.

### 3. Learning and Admission Components

| Component | Purpose | Key files | Status |
|---|---|---|---|
| Generic LearningEngine | Consume events and dispatch extractors/learners | [`src/aria/core/learning/__init__.py`](src/aria/core/learning/__init__.py), [`src/aria/core/learning/engine.py`](src/aria/core/learning/engine.py) | Implemented; startup call found in integration tests, not API startup |
| SkillExtractor | Build reusable skill candidates from successful traces | [`src/aria/core/learning/skill_extractor.py`](src/aria/core/learning/skill_extractor.py) | Requires at least three similar traces; in-memory trace staging |
| PolicyLearner | Convert HITL corrections, approvals, and rejections into policies | [`src/aria/core/learning/policy_learner.py`](src/aria/core/learning/policy_learner.py) | Functional when engine is active |
| UIRefRefiner | Adjust locator confidence from Hand outcomes | [`src/aria/core/learning/uiref_refiner.py`](src/aria/core/learning/uiref_refiner.py) | Functional handler; cleanup is a stub |
| LearningGuardrails | Candidate lifecycle, replay, Teacher review, confidence, demotion, rollback | [`src/aria/core/learning/guardrails.py`](src/aria/core/learning/guardrails.py) | Lifecycle held in an in-memory dictionary |
| Producer instrumentation | Normalize Hand and learning records | [`src/aria/core/learning/producer_instrumentation.py`](src/aria/core/learning/producer_instrumentation.py) | Implemented and tested |
| Learning metadata index | Queryable links among records, evidence, decisions, critiques, and effects | [`src/aria/core/learning/index_store.py`](src/aria/core/learning/index_store.py) | SQLite-backed and populated |
| Effect tracking | Compare prior/current error signatures and evidence | [`src/aria/core/learning/effect_tracking.py`](src/aria/core/learning/effect_tracking.py) | Produces improved/regressed/inconclusive verdicts |

The intended generic event subscriptions are:

- Hand started/completed/failed;
- plan and step events;
- session completion;
- human feedback/correction;
- Eye observations.

Because `setup_learning()` is not wired into the normal API startup path, these subscriptions should be treated as an available subsystem, not a proven always-on learner.

`LearningGuardrails` models a useful admission lifecycle:

```text
candidate -> validating -> quarantined/active -> aging -> retired
```

It applies trust constraints, replay status, Teacher review, observed success rate, confidence updates, repeated-failure demotion, negative constraints, and rollback. However, its item repository is process memory. A restart loses admission state unless another caller serializes it.

### 4. Adaptive Brain Components

ARIA has three later adaptive layers enabled by default task-start preferences:

#### Phase 51: Planner Policy Learning

Files:

- [`src/aria/core/brain/policy_learning_engine.py`](src/aria/core/brain/policy_learning_engine.py)
- [`src/aria/core/brain/policy_learning_config.py`](src/aria/core/brain/policy_learning_config.py)
- [`src/aria/core/brain/runtime_preferences.py`](src/aria/core/brain/runtime_preferences.py)

Inputs include Teacher feedback, runtime lessons, QLoRA run/evaluation metadata, recent execution records, and simulation feedback. It performs deterministic bounded TD-like updates with divergence, conflict, and safety-bias guards.

Limitation: state is stored in `state.memory_context["planner_policy_learning"]`. It may be carried within a task and surfaced in events, but it is not a durable cross-run policy repository.

#### Phase 52: Skill Library

Files:

- [`src/aria/core/brain/skill_library_engine_phase52.py`](src/aria/core/brain/skill_library_engine_phase52.py)
- [`src/aria/core/brain/skill_library_config.py`](src/aria/core/brain/skill_library_config.py)

The engine builds one-to-three-step windows from execution history. Positive candidates require all-success windows without policy, trust, or anti-bot violations. It records:

- preconditions and postconditions;
- action pattern and capability sequence;
- invariants and idempotency;
- policy/trust constraints;
- evidence and provenance;
- repeatability, drift, and quality signals.

Admission is score-based. Active status requires repeated success and bounded failure/drift; lower-quality candidates remain shadow candidates. The registry is capped, but it is stored in task `memory_context`, not a durable shared skill store. The QLoRA builder searches `artifacts/skills/*.json`, but no corresponding durable Phase 52 export path was established.

#### Phase 53: Learning Signal Fusion

Files:

- [`src/aria/core/brain/learning_signal_fusion_phase53.py`](src/aria/core/brain/learning_signal_fusion_phase53.py)
- [`src/aria/core/brain/learning_driven_planner_config.py`](src/aria/core/brain/learning_driven_planner_config.py)

It fuses world-model signals, Phase 51 policy updates, Phase 52 skills, and runtime lessons. The default mode is `rank_only`, so signals affect ranking without directly applying policy. A stronger `selective_apply` mode is required for guarded application.

### 5. Teacher/Judge and Governed Learning Artifacts

| Artifact | Purpose | Default lifecycle metadata | Key files |
|---|---|---|---|
| Policy patch | Proposed policy change | Expiry defaults to `None`; promotion governed separately | [`src/aria/core/teacher_judge/learning.py`](src/aria/core/teacher_judge/learning.py) |
| Memory note | Bounded memory recommendation | Payload TTL defaults to 86,400 seconds | Same |
| Evaluation case | Regression/evaluation material | Versioned provenance and digest | Same |
| Governed artifact | Signed/versioned promotion unit | Proposed through retired/rolled-back states | [`src/aria/core/learning_artifacts/`](src/aria/core/learning_artifacts/) |

Teacher/Judge creates the artifact triad only after an accepted Judge verdict. IDs and event keys are deterministic and an index prevents duplicate artifact creation. Production auto-apply is disabled by configuration; the default governed path is manual PR with evaluation, canary, sandbox, signing, and high-risk two-step approval gates.

Runtime trigger conditions include:

- low confidence;
- repeated typed failures or repeated error signatures;
- near retry exhaustion;
- state-insufficiency streaks;
- no observed world effect;
- high-risk or human-action boundaries.

The executor records the trigger, evidence references, critique consumption, Judge verdict, and subsequent effect as improved, regressed, or inconclusive.

Critical limitation: the executor runtime path can use `StubJudgeAdapter`, which returns an accepted low-risk verdict with score 87. Unless replaced in deployment, this is deterministic test scaffolding, not an independent production Judge.

### 6. Phase 73 Action/Outcome Ledger

Files:

- [`src/aria/core/learning/action_outcome_ledger.py`](src/aria/core/learning/action_outcome_ledger.py)
- [`scripts/demo/verify_live_shadow_ledger.py`](scripts/demo/verify_live_shadow_ledger.py)
- [`scripts/demo/compare_phase73_offline_vs_live_ledger.py`](scripts/demo/compare_phase73_offline_vs_live_ledger.py)
- [`ARIA_LIVE_SHADOW_LEDGER_73_2.md`](ARIA_LIVE_SHADOW_LEDGER_73_2.md)

The ledger is enabled by default. It is disabled only when
`ARIA_PHASE73_SHADOW_LEDGER_DISABLED` is set to `1`, `true`, or `yes`.

Default path:

```text
output/tasks/<task_id>/learning_trace/
  action_ledger.jsonl
  outcome_ledger.jsonl
  summary.json
  manifest.json
```

Runtime hooks cover task submission, resume, HITL response, Hand execution, terminal structured-result verification, and evidence linkage. Writes are explicitly audit-only and do not mutate runtime policy or QLoRA state.

Representative action/outcome shape:

```json
{
  "action_id": "act_...",
  "task_id": "...",
  "run_id": "...",
  "execution_id": "...",
  "step_id": "...",
  "component": "hand",
  "capability": "web.extract",
  "action_type": "browser_extract",
  "normalized_params": {},
  "safety": {},
  "hitl": {
    "required": true,
    "auto_approve": false,
    "automation_mode": false,
    "hidden_approval": false
  },
  "evidence_refs": [],
  "status": "completed",
  "sequence": 4,
  "shadow": true
}
```

```json
{
  "outcome_id": "out_...",
  "action_id": "act_...",
  "success": true,
  "status": "verified",
  "result": {},
  "metrics": {},
  "retry": {},
  "evidence_refs": [],
  "verifier": {},
  "human_feedback": {},
  "learning_signal": {},
  "sequence": 4
}
```

The verifier checks schema, action/outcome linkage, IDs, sequence, HITL safety flags, forbidden QLoRA/self-improvement markers, evidence-reference existence, and ledger-file hashes.

Limitations:

- IDs include time-dependent material, so retries are not content-idempotent.
- sequence generation reads the current file length, and append/manifest refresh is not protected by a transaction or lock;
- the verifier does not itself prove a real human identity;
- domain/URL contract checks are performed by surrounding Phase 72/73 harness verification, not by this ledger verifier;
- Phase 73.2 parity evidence is synthetic, while the fresh human-operated Phase 73.3 live proof remains pending.

## Data Flow

### 1. Current Learning Data Sources

#### Kafka and Event Streams

| Topic | Learning relevance | Nominal retention | Current caveat |
|---|---|---:|---|
| `agent.command.v1` | User/system task intent | 7 days | Raw intent, not admitted memory |
| `agent.plan.v1` | Planner decisions and step structure | 7 days | Used by trace/skill paths when wired |
| `hand.execution.v1` | Action start/result/error | Contract says 7 days | `config/default.yaml` indicates 30 days, creating drift |
| `hand.observation.v1` | Action observations and world effects | 30 days | Evidence linkage depends on producer instrumentation |
| `eye.observation.v1` | Perception/UI observations | 7 days | Generic learner subscription exists |
| `human.action.v1` | HITL approval, rejection, correction, feedback | 30 days | Policy learner consumes only if LearningEngine is active |
| `learning.artifact.v1` | Lessons, memory/learning artifacts | Infinite | Unbounded retention is a governance risk |
| `agent.error.v1` | Typed execution and system errors | 30 days | Useful negative signal source |
| `session.lifecycle.v1` | Session boundaries and outcomes | 7 days | Episode persistence is not guaranteed on every cleanup path |
| DLQ/quarantine topics | Invalid or repeatedly failing events | 30 days | Appropriate for forensic review, not automatic admission |
| Teacher/Judge request/run/critique topics | Critique-generation flow | 7 days | Triggered selectively |
| Judge verdict, policy candidate, patch, memory note, eval, rollout topics | Governed learning outputs | 30 days | Filesystem artifact copies may outlive topic data |

Teacher/Judge retry tiers are configured for seven days. The broker layer supports schema validation, fail-closed redaction, retry, DLQ, and quarantine. Event publisher duplicate retention includes an in-process one-hour cache, so broker-level or Redis idempotency remains necessary after restart.

#### Backend and Filesystem Sources

| Source | Contents | Consumer(s) | Retention status |
|---|---|---|---|
| `reports/agent_learning_events.jsonl` | Capability outcomes, semantic/structural success, evidence and policy fields | QLoRA builder, audits | No rotation/expiry found; approximately 9.9 MB at audit |
| `reports/scenario_*.jsonl` and related reports | Scenario-level outcomes | QLoRA builder | Builder samples recent files; source files remain |
| `data/llm/feedback/web_agent_runtime_lessons.jsonl` | Runtime success/failure lessons | Executor, BrowserAdapter, QLoRA builder | No file expiry; 282 rows and 58 unique stored lesson IDs at audit |
| `data/llm/feedback/negative_failure_memory.jsonl` | Aggregated negative patterns | QLoRA builder | 40 rows, 7 unique pattern IDs; current writer not located |
| `data/teacher/feedback.jsonl` and raw feedback files | Teacher critiques and metadata | Phase 51, QLoRA builder | No cleanup executor found |
| `data/artifacts/evidence/` | Evidence bundles and hashes | Verifiers, metadata index, Teacher/Judge | Policy says execution artifacts 30 days; no enforcer found |
| `data/artifacts/traces/` | Immutable execution traces | Replay, learning analysis | No retention executor found |
| `data/artifacts/learning_index/learning_index.db` | Learning/evidence/decision/effect metadata | Audit and query paths | No retention or compaction found |
| `data/artifacts/teacher_judge_runtime/` | Runtime Teacher/Judge outputs | Review and audit | No automatic expiry found |
| `data/learning/teacher_judge/` | Default Teacher/Judge artifacts | Learning/review | No automatic expiry found |
| `data/learning_artifacts/` or configured governed artifact root | Versioned governed artifacts | Promotion/rollback | Lifecycle states exist; retention tiers not enforced |
| `output/tasks/<task_id>/learning_trace/` | Phase 73 action/outcome ledger | Offline verifier and parity comparator | No cleanup policy found |
| `data/outcomes/` | Domain-specific job application lifecycle outcomes | Outcome tracker/reporting | Separate from canonical action/outcome learning join |
| user-context storage | Explicit/implicit feedback and preferences | Preference learner | History cleanup callable at 90 days |

#### Redis, Mem0, and Qdrant Sources

| Store/key/collection | Contents | Lifecycle |
|---|---|---|
| Working-memory keys | Current observations/actions/human input | Config drift: memory config says 3,600 seconds; default state config can produce 14,400 seconds |
| `runtime_lessons:<user_id>` | Up to 50 recent lessons | Seven-day TTL |
| HITL session and pending-index keys | Request, status, timestamps, expiry, response | Request expiry/fail-closed transitions |
| Mem0 episodic store | Experiences and outcomes | Configured 90 days, not enforced in local class |
| Mem0/Qdrant semantic collections | Skills, policies, and knowledge | Semantic memory configured without expiry |
| Qdrant `aria_agent_runs` | Runtime lesson run summaries | No collection-level expiry found |
| Qdrant `aria_memories` | General embedded memory | No collection-level expiry found |

Runtime lesson Qdrant vectors are deterministic eight-dimensional values derived from SHA-256 bytes. They are stable, but they are not semantic embeddings, so similarity quality should not be represented as semantic retrieval quality.

### 2. Decision, Error, Success, and Evidence Linkage

#### Decisions

Planner and executor decisions can be represented in:

- Kafka plan/step/execution events;
- execution trace step inputs and outputs;
- Phase 51 policy update summaries;
- Phase 52 selected skill/candidate summaries;
- Phase 53 fused ranking signals;
- SQLite decision contexts;
- Phase 73 action records.

The strongest join keys are `task_id`, `run_id`, `session_id`, `trace_id`,
`execution_id`, `operation_id`, `step_id`, and evidence-bundle references.
Not every source carries every key, so joins are currently source-specific.

#### Successes

Success records can include:

- Hand completion and observed-effect fields;
- semantic success and structural completion;
- policy/trust compliance;
- Teacher/Judge verdict and critique effect;
- evidence bundle paths and hashes;
- skill repeatability and drift metrics;
- Phase 73 outcome success/status;
- domain-specific outcome progression.

Phase 52 deliberately rejects candidate windows containing failure, policy, trust, or anti-bot violations. Skill candidates therefore represent positive reusable procedures, while failures are used as negative risk signals.

#### Failures

Executor runtime lessons store:

- normalized error signature;
- failed step and capability;
- normalized parameter fingerprint;
- attempt number;
- initial action and action fingerprints;
- screenshot/evidence path when available;
- suggested correction.

The executor emits learning events and can create capability-outcome records with semantic, structural, world-model, policy, skill, Teacher/Judge, and evidence fields.

#### Repeat Events

ARIA has several independent repeat controls:

- event-envelope idempotency keys;
- Redis consumer idempotency;
- Teacher/Judge deterministic event keys and artifact index;
- governed-artifact transition IDs;
- executor repeated-error and repeated-action-fingerprint detection;
- QLoRA exact and approximate token deduplication.

Runtime lesson repeat handling is defective. `append_runtime_lesson()` stamps the current time before generating a "stable" lesson ID, so the same logical lesson at another time receives another ID. File append does not enforce uniqueness, and retrieval can recompute IDs after adding source metadata. The current file demonstrates this with 282 rows but only 58 unique stored lesson IDs.

The executor still has a useful short-horizon guard: if consecutive attempts produce the same error signature and initial action fingerprints after lesson retrieval, it emits `learning_broken_repeated_mistake` and can stop retrying.

### 3. End-to-End Learning Flow as Implemented

```text
User/API task
  -> Brain planner/executor state
  -> Eye/Hand observations and actions
  -> Kafka events + execution trace + evidence bundle
  -> runtime lesson / Teacher-Judge trigger / Phase 73 shadow ledger
  -> metadata index and governed artifact candidates
  -> advisory retrieval by planner, executor, BrowserAdapter, Phase 51-53
```

The following desired final segment is not consistently wired:

```text
raw event
  -> canonical normalized learning record
  -> durable dedupe
  -> retention/privacy classification
  -> replay and evidence verification
  -> admission review
  -> active memory/skill/policy
  -> monitored effect
  -> decay/retirement/deletion
```

## Memory & Candidate Pools

### 1. Runtime Lesson Pool

Creation:

- generated from executor success/failure context;
- appended to JSONL;
- optionally pushed to Redis;
- summarized into Qdrant;
- emitted as a learning-artifact event.

Retrieval:

- scans the latest 400 file records using token overlap;
- loads recent Redis lessons;
- searches Qdrant run summaries;
- deduplicates by lesson ID;
- injects relevant lessons into executor/BrowserAdapter context.

Risks:

- timestamp-sensitive IDs;
- unbounded file;
- weak Qdrant vector semantics;
- no evidence-required admission threshold;
- no canonical update/tombstone path.

### 2. Negative Failure Pool

Artifact exists:

- [`data/llm/feedback/negative_failure_memory.jsonl`](data/llm/feedback/negative_failure_memory.jsonl)

Known fields include pattern identity, counts, source, and failure context. Existing rows show repeated aggregation, but a current producer for this file or `negative_failures:*` Redis keys was not found. It must therefore be classified as an existing artifact and QLoRA source with an unverified current update path.

### 3. Skill Candidate Pools

There are two separate mechanisms:

1. Generic `SkillExtractor`, which requires at least three similar successful traces and uses sequence similarity/generalization.
2. Phase 52 Skill Library, which creates bounded successful windows, calculates quality/risk/drift, and ranks candidates.

Neither is currently a complete durable, globally shared admission service:

- generic trace staging is in memory;
- Phase 52 registry is in task `memory_context`;
- governed skill export to the QLoRA builder's expected file glob was not proven.

### 4. Policy Candidate Pools

Sources:

- generic HITL PolicyLearner;
- Phase 51 bounded policy weights;
- Teacher/Judge policy patches;
- governed learning-artifact registry.

These pools have different semantics:

- HITL PolicyLearner writes semantic policies if the LearningEngine is active;
- Phase 51 updates are task-local numerical preferences;
- Teacher/Judge patches are reviewable proposals;
- governed artifacts have explicit promotion/rollback state.

They should not be merged without a canonical type and source-strength model.

### 5. QLoRA Candidate and Dataset Pools

Key files:

- [`src/aria/core/models/qlora_dataset.py`](src/aria/core/models/qlora_dataset.py)
- [`src/aria/core/models/qlora_pipeline.py`](src/aria/core/models/qlora_pipeline.py)
- [`src/aria/core/models/qlora_hygiene.py`](src/aria/core/models/qlora_hygiene.py)
- [`src/aria/core/models/qlora_background.py`](src/aria/core/models/qlora_background.py)
- [`scripts/llm/qlora_background_worker.py`](scripts/llm/qlora_background_worker.py)
- [`config/qlora.yaml`](config/qlora.yaml)

Candidate sources include:

- `reports/agent_learning_events.jsonl`;
- recent scenario reports;
- Teacher feedback;
- vision labels;
- runtime lessons;
- negative failure memory;
- approved skill/policy file globs;
- Redis runtime/failure keys;
- recent Kafka learning events.

The builder applies:

- source normalization and role filtering;
- quality thresholds;
- deterministic class/source balancing;
- exact and approximate token deduplication;
- maximum sample cap;
- minimum success and maximum failure ratios.

Observed generated dataset:

- 644 rows;
- 615 rows sourced from the main learning-event log;
- 29 runtime-lesson rows.

The pipeline has planned/running/trained/evaluated/promoted/failed states, frozen evaluation thresholds, role-specific quality gates, and model-registry/deployment support. At audit:

- four run records existed;
- one was failed and three planned;
- none were promoted;
- one run had accumulated 46 attempts;
- stale `D:\Projects\WorkFinder\...` paths remained in 12 run-record fields/commands;
- the model artifact directory was empty.

Governance gaps:

- no immutable dataset manifest with all source hashes;
- no per-row consent, license, PII class, retention class, or deletion lineage;
- no explicit train/eval split by user, trace, and time to prevent leakage;
- hygiene is applied to optional personalization input, not demonstrably to every bulk source row;
- `auto_materialize_learning_dataset` is declared but no call path was found;
- no maximum training-attempt cap;
- no dataset/run expiry policy;
- the development launcher auto-starts the background worker unless
  `ARIA_QLORA_WORKER_AUTOSTART` is disabled.

## Evidence Handling

### 1. Evidence Bundle

Key files:

- [`src/aria/core/artifacts/evidence_bundle.py`](src/aria/core/artifacts/evidence_bundle.py)
- [`src/aria/core/hand/`](src/aria/core/hand/)

Bundle layout:

```text
data/artifacts/evidence/<date>/<session>/<step>/<bundle>/
  manifest.json
  summary.json
  hashes.json
  redaction_report.json
  artifacts/...
```

Hand instrumentation derives a deterministic bundle identity from trace, step,
call, capability, status, payload digest, and error. Compact results,
observations, and errors are linked to the bundle.

The verifier confirms required core files and hashes listed artifact payloads.
It does not establish a single outer digest over every core metadata file, so
tampering with a non-covered metadata file may require a separate containing
manifest to detect.

Some bundles record redaction status as `"not_applied"` with only a minimal
redaction note. This is insufficient for a production learning pipeline that
may feed evidence into long-lived memory or model-training data.

### 2. Learning Metadata Index

SQLite path:

- [`data/artifacts/learning_index/learning_index.db`](data/artifacts/learning_index/learning_index.db)

Tables:

- `learning_records`;
- `evidence_bundles`;
- `decision_contexts`;
- `teacher_critique_consumption`;
- `learning_effect_records`.

Counts observed during audit:

| Table | Rows |
|---|---:|
| Learning records | 85 |
| Evidence bundles | 201 |
| Decision contexts | 202 |
| Teacher critique consumption | 85 |
| Learning effect records | 85 |

The index is useful for provenance and effect queries, but it stores metadata
and JSON snapshots rather than acting as the authoritative payload store.

### 3. Artifact Inventory

Observed inventory:

| Artifact family | File count | Approximate bytes |
|---|---:|---:|
| Execution traces | 20 | 136,086 |
| Evidence tree | 4,781 | 3,555,768 |
| Runtime Teacher/Judge | 244 | 197,202 |
| Governed policy patches | 223 | 224,560 |
| Governed memory notes | 170 | 180,245 |
| Governed evaluation cases | 170 | 236,987 |
| Task output tree | 48 | 59,926 |

These counts show active artifact generation, but not active expiry or archival.

## HITL & Learning

### 1. HITL Runtime Control

HITL state is stored in Redis under session-scoped keys and includes:

- request payload;
- status and transition timestamps;
- expiry;
- response;
- pending-index membership.

Response and transition paths use compare-and-set/idempotency controls. Timeout
behavior is fail-closed. Human actions are published to `human.action.v1`, and
task history stores normalized response metadata. Dashboard metrics can count
HITL interventions.

The executor derives approval metadata containing step, capability, reason,
nonce, and source. The approval nonce is consumed once.

### 2. HITL as a Learning Signal

When the generic LearningEngine is active:

- correction creates a candidate policy;
- approval reinforces a policy;
- rejection creates or strengthens a negative policy.

Teacher/Judge can also use human-action boundaries as a high-signal trigger.
Phase 73 records HITL action/outcome metadata and requires:

```json
{
  "auto_approve": false,
  "automation_mode": false,
  "hidden_approval": false
}
```

The verifier rejects unsafe true values. This proves recorded safety assertions,
not the physical identity of the operator.

### 3. Separation of Approval and Promotion

HITL approval authorizes an execution boundary. It does not automatically make
the associated behavior an active global policy. Teacher/Judge and governed
artifact promotion are separate gates. This separation is correct and should
be preserved in Phase 73.4.

## Retention/Decay Policies

### 1. Declared Policies

| Data class | Declared policy | Source |
|---|---|---|
| Working memory | 3,600 seconds in memory config; 14,400 seconds can be selected from default state config | [`config/memory.yaml`](config/memory.yaml), [`config/default.yaml`](config/default.yaml) |
| Working-memory max records | 100 | [`config/memory.yaml`](config/memory.yaml) |
| Episodic memory | 90 days | [`config/memory.yaml`](config/memory.yaml) |
| Semantic memory | Infinite (`-1`) | [`config/memory.yaml`](config/memory.yaml) |
| Runtime lessons in Redis | Seven days, max 50/user | [`src/aria/core/learning/lessons.py`](src/aria/core/learning/lessons.py) |
| Skill-extractor traces | 30-day cleanup intent | [`src/aria/core/learning/skill_extractor.py`](src/aria/core/learning/skill_extractor.py) |
| User history | Cleanup method defaults to 90 days | [`src/aria/core/user_context/storage.py`](src/aria/core/user_context/storage.py) |
| Credentials/secrets | 24-hour default TTL | [`config/data_governance.yaml`](config/data_governance.yaml) |
| Execution artifacts | 30 days | Same |
| Audit logs | 365 days | Same |
| System metadata | Infinite | Same |
| Deletion audit | 90 days | Same |
| Governed artifact hot tier | 7 days | [`config/learning_artifacts.yaml`](config/learning_artifacts.yaml), [`contracts/learning_artifacts/retention_policy.yml`](contracts/learning_artifacts/retention_policy.yml) |
| Governed artifact warm tier | 30 days | Same |
| Governed artifact archive | 365 days | Same |
| Memory notes | Payload TTL 86,400 seconds | [`src/aria/core/teacher_judge/learning.py`](src/aria/core/teacher_judge/learning.py) |
| Kafka learning artifact | Infinite | [`contracts/kafka/topics.yml`](contracts/kafka/topics.yml) |

### 2. Data-Governance Configuration Defect

[`config/data_governance.yaml`](config/data_governance.yaml) contains two
top-level `deletion` mappings under `data_governance`. Standard YAML parsing
keeps only the second mapping:

```yaml
deletion:
  secure_wipe_enabled: false
  require_confirmation: true
  grace_period_days: 7
```

The earlier declarations for hard delete, logical delete, and redaction are
silently overwritten. This is a production governance defect because effective
configuration differs from the apparent file content.

### 3. Decay, Forgetting, and Relearning

Files:

- [`src/aria/decay/decay.py`](src/aria/decay/decay.py)
- [`src/aria/decay/forgetting.py`](src/aria/decay/forgetting.py)
- [`src/aria/decay/relearning.py`](src/aria/decay/relearning.py)
- [`config/knowledge_decay.yaml`](config/knowledge_decay.yaml)

The model supports type-specific confidence thresholds for episodic, skill,
UI-reference, policy, and user knowledge. Relearning requires:

- explicit request;
- stable environment;
- trust at or above 0.6;
- fresh successful evidence.

Decay logs are configured for 180 days.

Implementation limitations:

- no persistent knowledge-unit repository or recurring scheduler was found;
- forgetting marks units `FORGOTTEN` and audits them but does not delete backing
  data from Redis, Mem0, Qdrant, JSONL, or filesystem stores;
- several declared forgetting triggers are not implemented;
- decay clamps confidence at the forgetting threshold while forgetting tests
  for confidence below the threshold, so decay alone may never trigger
  forgetting;
- relearning updates model state, but no end-to-end admission/persistence path
  was proven.

### 4. Governed Artifact Retention

The governed registry supports versions, provenance, digests, lifecycle
transitions, audit summaries, rollout events, optimistic transitions, rollback,
retirement, and transition-ID idempotency.

The hot/warm/archive retention policy is loaded and validated during promotion.
No worker was found that:

- moves artifacts between tiers;
- compresses archives;
- deletes expired payloads;
- writes deletion manifests;
- cascades deletion to the metadata index and evidence references.

### 5. QLoRA Retention

No explicit expiry was found for:

- generated datasets;
- QLoRA run records;
- failed-run retry history;
- trained adapter artifacts;
- source snapshots;
- source-to-row lineage;
- promoted-model lineage.

The absence of row-level source and deletion lineage prevents reliable
right-to-delete propagation into already materialized datasets.

## Retrieval and Replay

### 1. Retrieval

| Retriever | Method | Main limitation |
|---|---|---|
| Working memory | Recent bounded Redis records | Fallback TTL not enforced |
| Episodic memory | Mem0 similarity and outcome filter | Episode writes not guaranteed on every run end |
| Semantic memory | Mem0/Qdrant plus file-backed skill/policy/UI refs | No unified quality/expiry filter |
| Runtime lessons | File token overlap + Redis recency + Qdrant | Weak vector semantics and unstable IDs |
| Planner context | Deterministic budget over memory categories | Source quality and freshness are inconsistent |
| Phase 51 | Teacher, lesson, execution, QLoRA-run, simulation signals | Task-local learned state |
| Phase 52 | Registry ranking by quality/risk/drift | Task-local registry |
| Phase 53 | Fused ranking | Advisory `rank_only` default |

### 2. Replay

Files:

- [`src/aria/replay/engine.py`](src/aria/replay/engine.py)
- [`src/aria/core/artifacts/schemas/trace.py`](src/aria/core/artifacts/schemas/trace.py)
- [`scripts/replay_cli.py`](scripts/replay_cli.py)

ExecutionTrace is sufficiently rich to support replay design: it stores
observations, step inputs/outputs, retries, human feedback, counts, selected
skills/policies, and a content hash.

The current learning replay engine provides mock interfaces for LLM, UI, time,
and randomness. However, `_replay_step()` currently assigns the expected output
as the actual output. Counterfactual mode synthesizes a modified value and
reports that the final outcome changed. It does not re-run Brain planning,
executor decisions, policy gates, or Hand behavior.

Consequences:

- replay tests validate the scaffold and API shape;
- replay cannot currently detect planner/executor regressions;
- a guardrail promotion decision that trusts this replay can receive a false
  pass;
- counterfactual claims are illustrative, not causal evidence.

`scripts/replay_cli.py` is a separate event replay utility with dry-run/shadow/
apply and idempotency/effect gates. It should not be confused with deterministic
agent-decision replay.

## Gaps & Risks

### Critical

1. **No canonical learning-record authority.** Events, traces, lessons, evidence,
   metadata, skills, policy updates, and QLoRA rows have overlapping but
   inconsistent identity and lifecycle fields.
2. **Retention is mostly unenforced.** Policies exist, but filesystem, Mem0,
   Qdrant, SQLite, JSONL, and QLoRA artifacts lack a coordinated reconciler.
3. **YAML duplicate-key governance defect.** Effective deletion configuration
   silently drops hard/logical/redaction settings.
4. **Replay is not real re-execution.** It must not gate production promotion in
   its current form.
5. **QLoRA provenance is incomplete.** Materialized rows cannot be reliably
   traced through consent, PII class, source hash, retention, deletion, and
   train/eval split.
6. **Development QLoRA auto-start is unsafe by default.** A training worker can
   start unless explicitly disabled.
7. **Runtime Judge may be a permissive stub.** Accepted artifacts can be based
   on a fixed verdict if deployment does not replace the adapter.

### High

1. Generic event-driven learning is not proven to start with the API.
2. Phase 51 and Phase 52 learned state is task-local and lost across runs.
3. Runtime lesson identity is not idempotent, causing duplicate accumulation.
4. Consolidation can label aged records as successful without outcome proof.
5. Semantic/episodic retention settings are not implemented as deletions.
6. Phase 73 ledger append and manifest refresh are not transaction-safe under
   concurrency.
7. Evidence redaction can be marked not applied before data enters long-lived
   stores.
8. `learning.artifact.v1` has infinite broker retention without a clear privacy
   or deletion contract.

### Medium

1. Working-memory TTL differs between configuration sources.
2. Qdrant runtime lesson vectors are deterministic hashes, not semantic
   embeddings.
3. Evidence hashes do not form one outer digest over all bundle metadata.
4. Negative failure memory has artifacts but no located current writer.
5. OutcomeTracker is domain-specific and not joined to the canonical execution
   learning graph.
6. User-context cleanup is callable but not proven scheduled.
7. QLoRA run state contains stale WorkFinder paths and unbounded retry attempts.
8. In-process dedupe registries lose state on restart.

### Provenance Boundaries

- Phase 73.2 live-shadow implementation and synthetic parity are proven by
  tests and generated artifacts.
- A fresh human-operated Phase 73.3 live trace is not yet proven.
- Memory read/write, cross-run embeddings, policy refinement, and deterministic
  replay were not proven by the Phase 72/73 live demo series.
- Autonomous policy mutation and autonomous self-improvement remain absent or
  intentionally disabled.

## Research Summary

The comparison uses official project repositories and documentation available
on 2026-06-06.

### 1. LangGraph

Sources:

- [LangGraph GitHub](https://github.com/langchain-ai/langgraph)
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph memory concepts](https://docs.langchain.com/oss/python/concepts/memory)

Relevant patterns:

- graph state is checkpointed at super-step boundaries and organized by
  `thread_id`;
- node-level pending writes prevent completed parallel work from being repeated
  after a failure;
- historical checkpoints support resume, replay, and forked time travel;
- short-term thread state is separated from cross-thread long-term stores;
- long-term memories are namespaced and can be selectively indexed for semantic
  retrieval;
- the design distinguishes what should be stored from when it should be updated,
  including hot-path and background memory formation.

Lesson for ARIA:

- make task/run checkpoint state distinct from durable learning memory;
- persist pending writes and idempotency at the storage boundary;
- replay from immutable checkpoints by re-executing downstream nodes, not by
  copying expected outputs;
- namespace long-term memory and explicitly select indexable fields.

### 2. Letta

Sources:

- [Letta GitHub](https://github.com/letta-ai/letta)
- [Letta memory blocks](https://docs.letta.com/guides/core-concepts/memory/memory-blocks)
- [Letta archival memory](https://docs.letta.com/guides/agents/archival-memory/)

Relevant patterns:

- structured core-memory blocks remain visible in context without retrieval;
- blocks have labels, descriptions, values, character limits, and optional
  read-only protection;
- blocks can be shared among agents;
- archival memory is separated from bounded always-visible memory and accessed
  through retrieval tools.

Lesson for ARIA:

- distinguish bounded operational memory from archival evidence-backed memory;
- give every memory class an explicit purpose, namespace, size budget, and
  mutability policy;
- use read-only memory for policy and governance constraints;
- do not let evidence archives expand the always-visible planner context.

### 3. OpenHands

Sources:

- [OpenHands GitHub](https://github.com/OpenHands/OpenHands)
- [OpenHands Software Agent SDK](https://github.com/OpenHands/software-agent-sdk)
- [OpenHands event architecture](https://docs.openhands.dev/sdk/arch/events)
- [OpenHands conversation persistence](https://docs.openhands.dev/sdk/guides/convo-persistence)
- [OpenHands conversation forking](https://docs.openhands.dev/sdk/guides/convo-fork)

Relevant patterns:

- typed action, observation, message, and state events form an immutable
  append-only history;
- conversation state is derived from the event log;
- persisted event files are the trajectory authority;
- forks preserve source history while creating independent derived state;
- context condensation is represented as an event rather than destructive
  mutation of history.

Lesson for ARIA:

- select one append-only event/learning log as the authority and derive views,
  metrics, memories, and candidates from it;
- make compaction/condensation explicit and auditable;
- fork experiments and counterfactuals instead of mutating original traces;
- use locking/transactions for concurrent event append.

### 4. LLaMA-Factory

Sources:

- [LLaMA-Factory GitHub](https://github.com/hiyouga/LlamaFactory)
- [LLaMA-Factory dataset README](https://github.com/hiyouga/LlamaFactory/blob/main/data/README.md)
- [LLaMA-Factory dataset catalog](https://github.com/hiyouga/LlamaFactory/blob/main/data/dataset_info.json)

Relevant patterns:

- custom datasets are registered through an explicit `dataset_info.json`
  catalog;
- schemas map source columns into prompt/query/response or message fields;
- preference/ranking datasets explicitly map `chosen` and `rejected` values;
- dataset composition is configured rather than inferred from arbitrary files;
- LoRA/QLoRA training is separated from dataset registration and training
  configuration.

Lesson for ARIA:

- require an immutable dataset catalog entry and source manifest before
  training;
- model positive and negative examples explicitly rather than relying only on a
  generic success flag;
- make column/schema mapping, sample limits, and dataset composition reviewable;
- keep candidate admission, dataset materialization, training, evaluation, and
  promotion as separate state transitions.

## Recommendations

### Phase 73.4 Objective

Implement **Learning Data Retention and Memory Admission Design** as a governed
control plane. Phase 73.4 should define contracts and dry-run enforcement before
enabling any new automatic learning behavior.

### 1. Establish a Canonical Learning Record

Create one versioned schema used by importers from Kafka, traces, lessons,
Teacher/Judge, HITL, evidence, outcomes, and QLoRA sources.

Recommended minimum:

```json
{
  "schema_version": "learning-record.v1",
  "record_id": "lr_<content_hash>",
  "idempotency_key": "<stable normalized hash without timestamp>",
  "source": {
    "kind": "hand_outcome",
    "event_id": "...",
    "topic": "hand.execution.v1",
    "source_uri": "...",
    "source_hash": "sha256:..."
  },
  "scope": {
    "tenant_id": "...",
    "user_id": "...",
    "task_id": "...",
    "run_id": "...",
    "session_id": "...",
    "trace_id": "...",
    "execution_id": "...",
    "step_id": "..."
  },
  "signal": {
    "polarity": "positive|negative|mixed|neutral",
    "outcome": "success|failure|blocked|unknown",
    "error_signature": null,
    "repeat_count": 1,
    "semantic_success": true,
    "observed_effect": true
  },
  "evidence": {
    "bundle_ids": [],
    "verified": true,
    "redaction_status": "applied",
    "verifier_version": "..."
  },
  "governance": {
    "pii_class": "none|low|sensitive|prohibited",
    "consent_basis": "...",
    "retention_class": "raw_30d",
    "expires_at": "...",
    "admission_state": "observed",
    "human_review_required": false
  },
  "timestamps": {
    "observed_at": "...",
    "ingested_at": "...",
    "updated_at": "..."
  }
}
```

Use a database unique constraint on `idempotency_key`. Timestamp belongs in
metadata, not identity.

### 2. Separate Four Storage Classes

1. **Immutable raw event/evidence:** authoritative, append-only, short
   retention, strongest integrity.
2. **Normalized learning records:** deduplicated metadata and evidence links.
3. **Admitted operational memory:** bounded, scoped, quality-ranked, reversible.
4. **Frozen training datasets/models:** immutable snapshot manifest and lineage.

Do not use QLoRA datasets, semantic memory, or policy registries as the raw
system of record.

### 3. Implement an Explicit Admission State Machine

```text
observed
  -> normalized
  -> deduplicated
  -> privacy_checked
  -> evidence_verified
  -> scored
  -> quarantined/review_required
  -> admitted_shadow
  -> active
  -> decaying
  -> retired
  -> deleted/tombstoned
```

Recommended admission rules:

- failures become negative constraints only when the error is normalized,
  evidence-linked, and non-transient;
- repeated failure aggregates by stable environment/capability/parameter/error
  key rather than creating duplicate lessons;
- successful skills require at least two or three independent successful traces,
  semantic success, observed effect, and no policy/trust violation;
- HITL approval is an execution authorization, not sufficient learning
  promotion evidence;
- policy changes require Judge review, regression replay, and manual promotion;
- ambiguous or redaction-incomplete records remain quarantined.

### 4. Make Retention Enforceable

Add a dry-run-first retention reconciler that:

- enumerates Kafka references, JSONL, Redis, Mem0, Qdrant, SQLite, evidence,
  governed artifacts, QLoRA datasets, and model lineage;
- computes planned transitions/deletions;
- validates reference integrity;
- writes a signed deletion/retention manifest;
- applies changes idempotently;
- writes tombstones and audit events;
- supports legal hold and user deletion;
- verifies that deleted data is no longer retrievable.

Suggested initial policy, subject to governance approval:

| Class | Suggested policy |
|---|---|
| Raw task/event payloads | 30 days |
| Raw execution evidence | 30 days hot; metadata/digest up to 365 days |
| Runtime lessons | 30 days unless admitted; bounded per user/signature |
| Aggregated negative patterns | 90 days, refreshed only by new verified repeats |
| Episodic memory | 90 days |
| Candidate skills/policies | 30 days pending review |
| Active skills/policies | Review every 30 days; retire after 90 days inactive or on regression |
| HITL response payload | 30-90 days according to sensitivity; retain minimal audit metadata longer |
| QLoRA candidate snapshot | 30 days |
| Curated frozen dataset | 90 days unless linked to an active promoted model |
| Model/evaluation lineage | 365 days or release lifetime |
| Deletion tombstones | 90 days |

These are recommendations, not current ARIA behavior.

### 5. Replace Replay Scaffold Before Promotion Use

Build replay around immutable event/checkpoint state:

- load a trace at a named checkpoint;
- restore deterministic time, random seed, model fixture, policy version, and
  tool observations;
- execute the actual Brain reducer/planner/executor decision path;
- prohibit live network and side effects;
- compare state transitions, selected actions, policy decisions, and outputs;
- record divergence and fork counterfactual runs;
- never mark replay passed by assigning expected output to actual output.

Until then, `LearningGuardrails` should treat current replay as
`scaffold_unverified`, not `passed`.

### 6. Harden QLoRA Curation

- default the background worker to off;
- require an approved dataset manifest before creating a run;
- include source hashes, schema mappings, license/consent, PII result,
  retention, and deletion lineage;
- apply hygiene to every row;
- dedupe by normalized content and trace identity;
- split by user, trace, task, and time to prevent leakage;
- freeze evaluation sets independently from training sources;
- explicitly encode chosen/rejected or positive/negative pairs;
- cap retries and quarantine stale-path runs;
- prevent training if any source is expired, unverified, or unredacted;
- preserve exact dataset and code/config hashes for every trained adapter.

### 7. Resolve Immediate Defects Before Enabling Admission

1. Merge the duplicate `deletion` mappings in
   [`config/data_governance.yaml`](config/data_governance.yaml).
2. Choose one working-memory TTL source and test effective configuration.
3. Remove timestamps from runtime lesson and Phase 73 content identities.
4. Add transactional append/manifest update to the Phase 73 ledger.
5. Wire the generic LearningEngine explicitly or mark it disabled in runtime
   status.
6. Persist Phase 51/52 state through a governed repository if cross-run learning
   is intended.
7. Replace or fail closed on `StubJudgeAdapter` outside tests.
8. Disable QLoRA worker auto-start by default.
9. Repair stale WorkFinder paths and add a retry-attempt ceiling.
10. Add an outer evidence-bundle digest and require redaction verification.

### 8. Recommended Phase 73.4 Deliverables

- `learning-record.v1` JSON Schema/Pydantic contract;
- retention-class and admission-state enums;
- source-adapter contracts for Kafka, trace, lesson, HITL, evidence, and
  Teacher/Judge;
- stable idempotency-key specification;
- dry-run retention planner and signed deletion manifest schema;
- memory admission scorer with explicit positive/negative/repeat rules;
- cross-store reference-integrity verifier;
- QLoRA dataset manifest schema and leakage tests;
- replay status renamed or gated until real re-execution exists;
- tests for duplicate events, restart, concurrent append, expiry, user deletion,
  legal hold, evidence mismatch, redaction failure, and rollback.

### Final Recommendation

Proceed with Phase 73.4 as a **contract, index, and lifecycle-control phase**.
Do not enable automatic policy mutation, autonomous memory admission, or QLoRA
training from live data during this phase. First make every learning signal
stable, deduplicated, evidence-linked, privacy-classified, expirable, and
replayable. Once those controls are proven, admission can move from audit-only
to shadow mode and then to narrowly scoped active memory.

## Verification Notes

Focused unit validation was run against memory, decay, replay, QLoRA,
learning-index, lesson, guardrail, action/outcome ledger, adaptive Brain,
Teacher/Judge, and evidence components.

- Initial command used system Python 3.10 without `PYTHONPATH=src`.
  Collection failed with 24 environment/import errors and zero tests executed.
  The repository requires Python 3.11 or newer.
- Corrected command used `.venv\Scripts\python.exe` with `PYTHONPATH=src`.
  Result: **137 passed**.
- No live service, Kafka broker, Redis, Qdrant, browser, HITL, QLoRA training,
  replayed external action, or policy mutation was executed for this audit.
