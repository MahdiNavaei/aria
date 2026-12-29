# فاز ۵۳ — ادغام Learning-Driven Planner (Phase53)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase53 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Safe-by-Default`
- تاریخ اجرا: `2026-02-25`
- مسیر گزارش: `docs/Persian/phases/reports/phase-53-learning-driven-planner-integration.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/`

## 1) Assumptions (Checkpoint / Resume / Defaults)
- Resume از checkpoint `Docs/AGENTS_LEDGER.md` مورد `[52.1]` انجام شد.
- `Docs/AGENTS.md` و `Docs/AI_ENGINEERING_CONSTITUTION.md` قبل از ادامه Phase53 دوباره خوانده شدند.
- Prompt source: `C:\\Users\\paran\\Desktop\\prompt.txt` (Phase 53).
- Worktree از قبل dirty بود؛ هیچ action مخرب (`reset/clean/discard`) انجام نشد.
- Phase53 باید additive و backward-compatible بماند و لایه‌های Phase43–52 را نشکند.
- rollout mode پیش‌فرض امن:
  - `disabled` (safe baseline)
  - mode mapping tests: `advisory -> advisory_only`, `active -> rank_only`
  - ارجاع تست: `tests/unit/core/brain/test_learning_signal_fusion_phase53.py:70`

## 2) Architecture — What Phase 53 Adds vs Phase 52
Phase53 یک لایه یادگیری-محور روی Planner اضافه می‌کند که سیگنال‌های فازهای قبلی را **fuse** می‌کند و به‌صورت **guarded** وارد تصمیم‌گیری planner/executor می‌کند، بدون دادن authority مستقیم به Teacher در runtime.

### ماژول‌های Phase53
- `src/aria/core/brain/learning_driven_planner_config.py`
- `src/aria/core/brain/learning_signal_fusion_phase53.py`
- `src/aria/core/brain/learning_driven_planner_phase53.py`

### Integration points (Planner / Executor)
- Planner integration entry:
  - `src/aria/core/brain/nodes/planner.py:1107` (`_build_learning_driven_phase53_planner_context`)
- Planner context injection refs:
  - `src/aria/core/brain/nodes/planner.py:286`
  - `src/aria/core/brain/nodes/planner.py:535`
  - `src/aria/core/brain/nodes/planner.py:619`
- Executor runtime annotation + propagation refs:
  - `src/aria/core/brain/nodes/executor.py:3016`
  - `src/aria/core/brain/nodes/executor.py:3076`
  - `src/aria/core/brain/nodes/executor.py:4071`
  - `src/aria/core/brain/nodes/executor.py:4185`

### Phase53 behavior summary
- Planner:
  - learning signals را fuse می‌کند
  - decision/policy/skill/world/go-no-go summaries می‌سازد
  - در `memory_context` inject می‌کند
  - در modeهای امن، رفتار baseline را حفظ می‌کند
- Executor:
  - summaries را از memory/runtime phase53 context می‌گیرد
  - compact forms را به `ExecutionResult` و payload/result attach می‌کند
  - verbose forms را در `memory_context` نگه می‌دارد
  - parse-back replay را برای فیلدهای additive Phase53 robust نگه می‌دارد

## 3) Interfaces — Signal Fusion Schema + Versioning
Phase53 یک interface versioned برای fusion تعریف می‌کند.

### Engine / Interface refs
- `src/aria/core/brain/learning_signal_fusion_phase53.py:49` (`LearningSignalFusionPhase53Engine`)
- `src/aria/core/brain/learning_signal_fusion_phase53.py:137` (`fuse(...)`)
- deterministic compacting:
  - `src/aria/core/brain/learning_signal_fusion_phase53.py:81`
  - `src/aria/core/brain/learning_signal_fusion_phase53.py:267`
- line-ref artifact:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_signal_fusion.txt`

### Canonical fused signal families (planner-consumable)
- `world_model_signals`
- `policy_learning_signals`
- `skill_library_signals`
- `runtime_lessons_signals`

### Versioning / Determinism
- summaries versioned (`phase53.summary.v1`) و fingerprinted هستند.
- deterministic serialization + compact/verbose forms implemented and tested.
- evidence:
  - `sample_learning_signal_fusion_verbose.json`
  - `sample_learning_signal_fusion_compact.json`
  - `payload_size_budget_report_phase53.json`

## 4) Planner Integration — High/Mid/Low Influence (Guarded)
Phase53 planner layer روی تصمیم‌گیری اثر می‌گذارد فقط وقتی mode/config اجازه دهد.

### Planner integration refs
- `src/aria/core/brain/nodes/planner.py:286` (template path integration)
- `src/aria/core/brain/nodes/planner.py:535` (LLM/general path integration)
- `src/aria/core/brain/nodes/planner.py:295`
- `src/aria/core/brain/nodes/planner.py:544`
- `src/aria/core/brain/nodes/planner.py:1235` (`selected_plan_changed` diagnostics)
- line-ref artifact:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_planner_integration.txt`

### Rollout modes (safe-by-default)
- `disabled` (default): no decision change
- `advisory_only`: signals/logs only, no decision change
- `rank_only`: deterministic re-ranking only (no structural plan mutation requirement beyond selected candidate)
- `selective_apply`: guarded apply under thresholds/guardrails

### Evidence-backed behavior
- disabled mode safe behavior:
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:24`
- advisory_only no decision change:
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:40`
- rank_only deterministic + non-structural:
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:60`
- selective_apply freeze respected:
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:81`

## 5) Policy Gating + Drift Guardrails + Freeze Reasons
Phase53 policy application را مستقیم و بدون guardrail اعمال نمی‌کند. application به quality/magnitude/freeze signals و allowlist کلاس وزن‌ها وابسته است.

### Config thresholds refs
- `src/aria/core/brain/learning_driven_planner_config.py:15`
- `src/aria/core/brain/learning_driven_planner_config.py:17`

### Policy gating logic refs
- weight class allowlist:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:53`
- threshold / freeze handling:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:217`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:226`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:228`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:233`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:235`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:237`
- line-ref artifact:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_policy_gating.txt`

### Evidence samples
- applied case:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/sample_policy_application_applied.json`
- frozen case:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/sample_policy_application_frozen.json`

### What is logged (deterministic diagnostics)
- `applied` / `not applied`
- `guardrail_decision`
- `freeze_reason`
- `threshold_failures`
- selected/rejected weight classes

## 6) Skill Influence & Composition Safeguards
Phase53 skill library signals را advisory/guarded وارد planner می‌کند، اما privilege escalation نمی‌دهد.

### Skill influence refs
- extracted signal usage (`selected_skill_id`):
  - `src/aria/core/brain/learning_signal_fusion_phase53.py:213`
- non-privileged influence decision:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:244`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:246`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:249`
- line-ref artifact:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_skill_influence.txt`

### Safety guarantees in implementation
- `can_bypass_gates = false`
- `binding_result = fallback_to_legacy_planning` when binding/preconditions not suitable
- composition influence remains capped/advisory by config/mode

### Evidence / tests
- non-privileged skill behavior and policy drift freeze path:
  - `tests/unit/core/brain/test_learning_signal_fusion_phase53.py:126`

## 7) Observability — Compact vs Verbose, Budgets, Deterministic Truncation
Phase53 summaries را در فرم compact/verbose و versioned تولید می‌کند و compaction deterministic دارد.

### Summary families added (compact/verbose)
- `learning_signal_fusion_summary`
- `learning_driven_planning_summary`
- `policy_application_summary`
- `skill_influence_summary`
- `world_model_influence_summary`
- `go_no_go_readiness_summary`
- + explicit:
  - `decision_justification_record`
  - `shadow_mode_divergence_report`

### Observability refs
- compact helper:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:90`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:138`
- decision justification / shadow / go-no-go summary generation:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:292`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:306`
  - `src/aria/core/brain/learning_driven_planner_phase53.py:320`
- executor sanitization + payload merge:
  - `src/aria/core/brain/nodes/executor.py:2969`
  - `src/aria/core/brain/nodes/executor.py:3076`
  - `src/aria/core/brain/nodes/executor.py:4071`
  - `src/aria/core/brain/nodes/executor.py:4185`
- line-ref artifact:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_observability.txt`

### Payload budget findings (evidence-backed)
- hard-cap budget: `1200 bytes`
- all compact summaries within budget
- deterministic repeat equality = `true`
- evidence:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/payload_size_budget_report_phase53.json`

### Sample artifacts
- `sample_learning_driven_planning_summary_compact.json`
- `sample_learning_driven_planning_summary_verbose.json`
- `sample_shadow_mode_divergence_report.json`

## 8) Test Matrix (Exact Pass Counts + Log Paths)
### Phase53 targeted suites
- `15 passed`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_phase53_targeted.log`

### Core regression (Phases 43–53 coexistence)
- `149 passed`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_phase53_core_regression.log`

### Idempotency / telemetry / adapter / evidence contracts
- `17 passed`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_idempotency_kafka_contracts.log`

### Replay hashing + golden traces
- `9 passed`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_replay_golden.log`

### Legacy consumers (learning/websocket)
- `2 passed`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_legacy_consumers.log`

### Compile sanity
- `PASS`
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/py_compile_phase53.log`

### Test line refs inventory
- `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_line_refs_tests.txt`

## 9) Replay / Golden / Kafka / Legacy Compatibility Status
### Replay / golden compatibility
- replay + golden suite passed (`9 passed`)
- disabled mode tests preserve baseline behavior:
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:24`
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py:40`

### Kafka envelope / topic contract safety
- No Kafka envelope/topic contract changes.
- evidence:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/git_diff_event_contract_paths.txt` (empty)

### Legacy consumers
- learning/websocket legacy integration tests passed (`2 passed`)
- log:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/pytest_legacy_consumers.log`

## 10) Performance / Payload Budget Findings
### Payload budget
- `payload_size_budget_report_phase53.json` نشان می‌دهد:
  - `all_within_budget = true`
  - `deterministic_repeat_equal = true`
  - همه summaries زیر hard-cap `1200` bytes

### Performance sanity (synthetic, no network I/O)
- `performance_sanity_report_phase53.json`:
  - `fusion_avg_ms ≈ 0.170506`
  - `planner_context_avg_ms ≈ 1.134269`
  - `iterations = 100`
- Notes:
  - benchmark synthetic و local است (runtime production benchmark نیست)

## 11) Adversarial Analysis (Failure Modes + Mitigations)
### Failure mode A — Policy drift / noisy update signal
- خطر: policy update magnitude بالا یا quality پایین باعث اعمال influence خطرناک شود.
- mitigation implemented:
  - deterministic freeze + explicit `freeze_reason`
  - threshold checks + allowlist of weight classes
- evidence:
  - `sample_policy_application_frozen.json`

### Failure mode B — Skill-based privilege escalation
- خطر: skill influence باعث bypass policy/trust/HITL شود.
- mitigation implemented:
  - `can_bypass_gates = false`
  - binding result fallback to legacy planning
- refs:
  - `src/aria/core/brain/learning_driven_planner_phase53.py:249`

### Failure mode C — Payload bloat / non-deterministic truncation
- خطر: summaries large شوند و event payload را بشکنند یا truncate nondeterministic شود.
- mitigation implemented:
  - compact summary builder + hard-cap compaction
  - deterministic compact serialization checks
- evidence:
  - `payload_size_budget_report_phase53.json`

### Failure mode D — Replay parse-back breakage on additive fields
- خطر: future/missing/null fields parse-back را بشکنند.
- mitigation implemented + tested:
  - executor parse-back sanitization path
  - test:
    - `tests/unit/core/brain/test_executor_learning_driven_phase53.py:110`

### Failure mode E — Unsafe runtime gate bypass via learned decisions
- خطر: learned signal runtime gateها را دور بزند.
- current status:
  - no bypass path added; policy wall/trust gate/HITL semantics untouched
  - go/no-go summary checks include bypass flag detection

## 12) Implementation Scope (Implemented vs Verified)
### Implemented in this turn
- `src/aria/core/brain/learning_driven_planner_phase53.py` (new)
- Additive contracts on:
  - `src/aria/core/schemas/execution.py`
  - `src/aria/core/brain/state.py`
- Planner integration:
  - `src/aria/core/brain/nodes/planner.py`
- Executor integration + replay/payload sanitization/summary propagation:
  - `src/aria/core/brain/nodes/executor.py`
- Phase53 tests:
  - `tests/unit/core/brain/test_learning_signal_fusion_phase53.py`
  - `tests/unit/core/brain/test_planner_learning_driven_phase53.py`
  - `tests/unit/core/brain/test_executor_learning_driven_phase53.py`
  - `tests/unit/core/hand/test_contracts_learning_driven_phase53.py`

### Verified / reused from existing prior phases
- Phase47–52 world-model / adaptive / policy-learning / skill-library signals are consumed via existing summaries/artifacts.
- No Kafka envelope/topic contract changes.
- Existing replay/golden/idempotency/legacy suites still pass with Phase53 coexistence.

### Traceability artifacts
- file inventory:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/artifact_file_index.txt`
- touched files snapshot:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/phase53_touched_files.txt`
- diff artifacts:
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/git_diff_stat_phase53.txt`
  - `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/git_diff_phase53.patch`

## 13) FINAL GO/NO-GO DECISION (Phase54 Readiness)
### Decision: `GO`

### GO checklist validation
- [x] All required test suites passed
  - targeted `15`, core `149`, idempotency/contracts `17`, replay/golden `9`, legacy `2`, compile `PASS`
- [x] No Kafka envelope/topic contract changes
  - `git_diff_event_contract_paths.txt` empty
- [x] Golden/replay compatibility preserved when disabled
  - replay/golden suite pass + disabled/advisory tests
- [x] Policy wall / trust gate / HITL not bypassed
  - no bypass logic introduced; skill influence explicitly non-privileged
- [x] Payload budgets satisfied with deterministic compaction
  - `payload_size_budget_report_phase53.json`
- [x] Legacy consumers pass
  - `pytest_legacy_consumers.log`
- [x] No destructive git actions occurred

### Go/No-Go readiness summary artifact
- `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/sample_learning_driven_planning_summary_compact.json`
- `docs/Persian/phases/reports/artifacts/phase-53-learning-driven-planner-integration/sample_shadow_mode_divergence_report.json`

