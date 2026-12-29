# فاز 51.2 — سخت‌سازی Planner Heuristic & Policy Learning Engine (Rollout Safety / Guardrails / Diagnostics)

## 1. Assumptions
- این فاز روی **Phase 51 baseline** سوار شده و آن را بازنویسی نمی‌کند؛ فقط hardening عملیاتی/امنیتی/diagnostics اضافه می‌کند.
- scope این turn فقط Phase 51.2 بوده و باید **additive / backward-compatible** بماند.
- فایل‌های Kafka envelope/topic نباید تغییر کنند:
  - `src/aria/models/events/envelope.py`
  - `src/aria/core/events/envelope_contract.py`
  - `src/aria/adapters/kafka/event_bus.py`
- replay hashing / golden traces / idempotency / legacy consumers باید بدون drift پاس بمانند.
- worktree پروژه از قبل dirty بوده؛ diff/artifactها در این گزارش **scoped** به فایل‌های Phase 51.2 هستند.

### Implemented In This Turn
- rollout/config hardening + guardrails expansion + signal quality diagnostics + compact/verbose summary hardening + payload truncation hard-cap + parse-back/serialization robustness checks + tests/artifacts/report.

### Already Existed And Verified (در این فاز دوباره re-validate شد)
- core Phase 51 policy-learning engine integration در planner/executor
- propagation additive به `ExecutionResult` / `ExecutionRecord` / payload
- core regression suites فازهای 43 تا 51

## 2. Architecture
### Scope فنی Phase 51.2 (چه چیزی از Phase 51 باقی مانده بود و چرا)
Phase 51 core وجود داشت، اما برای rollout production-safe این gaps باقی بود:
- config/rollout gating دقیق و deterministic
- guardrail diagnostics شفاف (freeze_reason / guardrail_decision / budgets)
- کیفیت/اعتبار سیگنال‌ها (teacher / qlora / runtime / simulation)
- compact/verbose diagnostics و payload-size control
- parse-back/serialization hardening برای payloadهای malformed/legacy/future-additive

### معماری hardening (text flow)
```text
Config Load (state.user_preferences.planner_policy_learning)
  -> normalize rollout_mode / diagnostics_mode
  -> sanitize thresholds (bounds, NaN/invalid)
  -> strict-mode invalid combo fallback (safe advisory)
  -> config_fingerprint

Planner pre-plan loop (existing Phase51 path)
  -> collect teacher/qlora/runtime signals
  -> normalize + quality summaries
  -> conflict diagnostics + confidence/reward traces
  -> guarded policy update (bounded deltas / budgets / freeze)
  -> rollout gate (weight overrides allowed or not)
  -> summary metadata + compact/verbose views

Planner finalize cycle (existing Phase51 path)
  -> collect simulation feedback
  -> merge signal quality + conflict diagnostics
  -> guarded update + rollout gate
  -> summary metadata + compact/verbose views

Executor feedback loop (existing Phase51 path)
  -> collect runtime outcome signal
  -> merge diagnostics + guarded update
  -> compact summary for payload + verbose summary in memory_context
  -> sanitizer for parse-back/payload propagation
```

### فایل‌های اصلی hardening
- `src/aria/core/brain/policy_learning_config.py`
- `src/aria/core/brain/policy_learning_engine.py`
- `src/aria/core/brain/nodes/executor.py`
- (integration verification only) `src/aria/core/brain/nodes/planner.py`

## 3. Contracts & Schemas
### Contract impact (additive / no-break)
- **هیچ schema جدیدی به Kafka envelope/topic contract اضافه/تغییر داده نشد**.
- Phase 51 field موجود (`planner_policy_learning_summary`) حفظ شد و فقط **shape آن standardized + versioned** شد.
- compact payload emission همچنان additive است و در `payload.result.planner_policy_learning_summary` می‌نشیند.

### Summary schema hardening (Phase 51.2)
- `summary_schema_version = "phase51.2.summary.v1"`
  - `src/aria/core/brain/policy_learning_engine.py:61`
- metadata fields hardening:
  - `rollout_mode`, `diagnostics_mode`, `strict_mode`, `config_fingerprint`
  - `src/aria/core/brain/policy_learning_engine.py:156`

### Parse-back / serialization robustness
- `ExecutorNode` parse-back مسیر synthetic reconstruction برای `planner_policy_learning_summary` را sanitize می‌کند:
  - `src/aria/core/brain/nodes/executor.py:3736`
  - `src/aria/core/brain/nodes/executor.py:3737`
- payload merge هم قبل از انتشار sanitize می‌شود:
  - `src/aria/core/brain/nodes/executor.py:3879`
  - `src/aria/core/brain/nodes/executor.py:3880`

### Evidence (contract safety)
- Kafka event-contract diff:
  - `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/git_diff_event_contract_paths.txt`
  - نتیجه: خالی (unchanged)

## 4. Implementation
### 4.1 Config + Rollout Safety Hardening (Implemented This Turn)
#### تغییرات
- rollout modes صریح:
  - `disabled`, `advisory_only`, `planner_weight_override_only`, `planner_and_executor_feedback_loop`
  - `src/aria/core/brain/policy_learning_config.py:42`
- diagnostics mode:
  - `compact | verbose`
  - `src/aria/core/brain/policy_learning_config.py:48`
- strict mode:
  - `src/aria/core/brain/policy_learning_config.py:49`
- config fingerprint deterministic:
  - `src/aria/core/brain/policy_learning_config.py:63`
- backward-compatible rollout normalization:
  - `src/aria/core/brain/policy_learning_config.py:69`
- threshold sanitization / fallback:
  - `src/aria/core/brain/policy_learning_config.py:90`
  - `src/aria/core/brain/policy_learning_config.py:171`
- strict mode invalid combo fallback (no enabled sources => safe advisory):
  - `src/aria/core/brain/policy_learning_config.py:181`

#### رفتار فعلی
- اگر config malformed باشد یا thresholdها invalid باشند، loader deterministic fallback به config safe می‌دهد (no crash).
- legacy `mode='advisory'` همچنان behavior سازگار Phase51 را حفظ می‌کند (mapping داخلی rollout).

### 4.2 Policy Update Safety + Drift Guardrails (Implemented This Turn)
#### Guardrail hardening در `PolicyLearningEngine`
- rollout gating helpers:
  - `src/aria/core/brain/policy_learning_engine.py:67`
  - `src/aria/core/brain/policy_learning_engine.py:81`
  - `src/aria/core/brain/policy_learning_engine.py:88`
  - `src/aria/core/brain/policy_learning_engine.py:94`
- disabled summary استاندارد:
  - `src/aria/core/brain/policy_learning_engine.py:97`
- weight update guardrails:
  - `src/aria/core/brain/policy_learning_engine.py:1224`
  - شامل:
    - max delta per update
    - cumulative delta budget per cycle
    - strict-mode freeze on high-confidence conflicts
    - guardrail_decision / freeze_reason diagnostics

#### rollout-safe planner/executor behavior
- planner preplan path اگر rollout اجازه weight override ندهد:
  - `adaptive_weight_overrides = None`
  - `guardrail_decision = rollout_mode_no_planner_weight_override`
  - refs: `src/aria/core/brain/policy_learning_engine.py:632`, `src/aria/core/brain/policy_learning_engine.py:646`
- planner finalize cycle هم همین gating را حفظ می‌کند:
  - `src/aria/core/brain/policy_learning_engine.py:742`
- executor feedback loop اگر rollout اجازه loop ندهد:
  - `executor_td_update.guardrail_decision = rollout_mode_no_executor_feedback_loop`
  - `src/aria/core/brain/policy_learning_engine.py:1608`
  - `src/aria/core/brain/policy_learning_engine.py:1617`

### 4.3 Signal Quality Validation Layer (Implemented This Turn)
#### normalization + quality summaries
- per-signal `quality_summary` extraction and defaults:
  - `src/aria/core/brain/policy_learning_engine.py:189`
  - `src/aria/core/brain/policy_learning_engine.py:201`
- teacher feedback quality handling:
  - `src/aria/core/brain/policy_learning_engine.py:811`
  - `src/aria/core/brain/policy_learning_engine.py:857`
- qlora signal quality handling:
  - `src/aria/core/brain/policy_learning_engine.py:894`
  - `src/aria/core/brain/policy_learning_engine.py:926`
- runtime/simulation quality handling:
  - `src/aria/core/brain/policy_learning_engine.py:958`
  - `src/aria/core/brain/policy_learning_engine.py:1080`
  - `src/aria/core/brain/policy_learning_engine.py:1099`
  - `src/aria/core/brain/policy_learning_engine.py:1133`

#### conflict / confidence / reward traces
- signal conflict diagnostics:
  - `src/aria/core/brain/policy_learning_engine.py:220`
- confidence aggregation trace:
  - `src/aria/core/brain/policy_learning_engine.py:271`
- reward shaping trace:
  - `src/aria/core/brain/policy_learning_engine.py:282`

### 4.4 Observability / Debuggability Hardening (Implemented This Turn)
#### compact + verbose summary views
- summary metadata versioning/fingerprint:
  - `src/aria/core/brain/policy_learning_engine.py:156`
- view generation:
  - `src/aria/core/brain/policy_learning_engine.py:125`
- payload compact helper:
  - `src/aria/core/brain/policy_learning_engine.py:142`

#### truncation / redaction hard-cap (Phase 51.2 hardening fix)
- truncation logic with hard size cap fallback:
  - `src/aria/core/brain/policy_learning_engine.py:305`
- deterministic `summary_compaction` fingerprint and capped `truncated_fields`
- final emergency fallback keeps only essential keys if still oversized

#### Executor consistency across memory/result/history/payload
- verbose summary stored in memory context:
  - `memory_context["planner_policy_learning"]`
- compact summary stored separately:
  - `memory_context["planner_policy_learning_compact"]`
- runtime compact size metric:
  - `memory_context["planner_policy_learning_runtime"]["payload_compact_bytes"]`
  - `src/aria/core/brain/nodes/executor.py:2823`
  - `src/aria/core/brain/nodes/executor.py:2848`
  - `src/aria/core/brain/nodes/executor.py:2857`
- `ExecutionResult`/`ExecutionRecord` attach:
  - `src/aria/core/brain/nodes/executor.py:2779`
  - `src/aria/core/brain/nodes/executor.py:2783`
- payload propagation sanitize:
  - `src/aria/core/brain/nodes/executor.py:3879`

### 4.5 Deterministic fallback / malformed payload behavior (Implemented This Turn + Verified)
#### parse-back robustness
- `ExecutorNode` sanitizer tolerates:
  - missing field
  - null
  - malformed type (e.g. list instead of dict)
  - unknown additive keys
  - NaN/Inf-like floats (converted to `None` in sanitizer path)
- sanitizer:
  - `src/aria/core/brain/nodes/executor.py:2790`

### 4.6 Guardrails and fallback decision flow (text diagram + pseudocode)
#### Text diagram
```text
Collect signals (teacher / qlora / runtime / simulation)
  -> normalize malformed records
  -> build quality summaries
  -> build conflict diagnostics + confidence/reward traces
  -> _update_policy_weights(...)
       -> if strict_mode + high_confidence_conflict => freeze
       -> if low confidence / high divergence / missing signals => guardrail path
       -> apply per-weight clip
       -> apply cumulative delta budget
       -> produce td_diag (guardrail_decision/freeze_reason/etc.)
  -> apply rollout gate
       -> planner overrides allowed? else adaptive_weight_overrides=None
       -> executor feedback loop allowed? else executor_td_update=no-op guarded
  -> build summary metadata + compact/verbose views
  -> payload compact summary (sanitized + hard capped)
```

#### Pseudocode (current Phase51.2 behavior)
```text
summary = collect_and_normalize_feedback(...)
signal_quality = quality_summaries(...)
conflict = compute_signal_conflict(...)
confidence = aggregate_confidence(...)
reward = shape_reward(...)

updated_state, td_diag = update_policy_weights(
  reward, confidence, divergence, conflict, thresholds, strict_mode
)

if rollout disallows planner weight overrides:
  updated_state = previous_policy_state
  td_diag.guardrail_decision = "rollout_mode_no_planner_weight_override"
  summary.adaptive_weight_overrides = None
else:
  summary.adaptive_weight_overrides = updated_state.adaptive_weight_overrides

if executor feedback finalize and rollout disallows executor loop:
  emit executor_td_update with update_applied=False + freeze_reason rollout gate
  keep prior planner summary

summary = ensure_metadata(summary)
summary.summary_views = {compact, verbose}
payload_summary = sanitize(compact_summary_for_payload(summary))
```

## 5. Tests
### 5.1 Targeted Phase 51.2 tests (Implemented This Turn)
فایل‌های جدید/گسترش‌یافته:
- `tests/unit/core/brain/test_policy_learning_hardening_phase51_2.py`
- `tests/unit/core/brain/test_planner_executor_policy_learning_hardening_phase51_2.py`

پوشش:
- config validation + rollout modes + safe defaults
- threshold sanity + invalid combo fallback
- teacher/qlora malformed input quality summaries
- NaN/Inf sanitization
- weight clipping + cumulative budget
- strict-mode freeze on high-confidence conflicts
- compact vs verbose summary truncation
- conflict diagnostics + confidence/reward traces
- determinism (same input => same compact summary)
- planner/executor integration for disabled/advisory/override-only modes
- payload compact consistency vs memory verbose
- parse-back sanitizer compatibility for malformed/future-additive payload

نتیجه:
- `15 passed`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/pytest_phase51_2_targeted.log`

### 5.2 Core regression (Phase43–51 + 51.2 hardening compatibility)
نتیجه:
- `149 passed`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/pytest_phase51_core_regression.log`

### 5.3 Idempotency / Telemetry / Adapter / Evidence contract tests
نتیجه:
- `14 passed`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/pytest_idempotency_kafka_contracts.log`

### 5.4 Replay hashing + golden traces
نتیجه:
- `9 passed`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/pytest_replay_golden.log`

### 5.5 Legacy consumer compatibility
نتیجه:
- `2 passed`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/pytest_legacy_consumers.log`

### 5.6 Compile sanity
نتیجه:
- `PASS`
- لاگ: `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/py_compile_phase51_2.log`

## 6. Self-Review & Adversarial Analysis
### What Was Implemented In This Turn (explicit)
1. rollout/config hardening + source toggles/strict mode validation
2. signal quality summaries (teacher/qlora/runtime/simulation)
3. conflict diagnostics + confidence/reward traces
4. compact/verbose summary views + schema version
5. payload truncation hard-cap and deterministic compaction metadata
6. rollout-aware guardrail decisions (planner override / executor loop)
7. executor sanitize + payload parse-back robustness path
8. targeted Phase51.2 adversarial tests

### Already Existed And Verified (explicit)
1. Phase51 core planner/executor policy-learning loop integration
2. additive propagation to execution result/history/payload
3. replay/golden and legacy consumer compatibility expectations

### Adversarial findings addressed in this turn
- **Compact summary oversize despite truncation**:
  - fixed by hard-cap fallback path in `_redact_and_truncate_summary(...)`
  - evidence:
    - `sample_payload_before_after_truncation.json`
    - `sample_policy_learning_summary_compact.json`
- **Advisory-only rollout still surfacing `adaptive_weight_overrides`**:
  - gated top-level field in planner/executor final summaries
- **Parse-back test depending on old helper name**:
  - hardened tests to validate sanitizer path directly and optional legacy helper only if present

### Failure/Fallback scenarios covered (Phase51.2 prompt mapping)
1. teacher file missing/malformed -> quality summary + fallback (tested)
2. qlora file malformed rows -> quality summary + fallback (tested)
3. runtime outcomes absent/inconsistent -> disabled/low-confidence path (tested via executor scenarios and engine defaults)
4. simulation summaries missing keys -> fallback defaults (covered in planner finalize tests)
5. conflicting high-confidence signals -> strict freeze path (tested)
6. high divergence + low confidence freeze/guard path -> `_update_policy_weights` guardrail behavior (tested/verified)
7. summary payload oversize -> truncation hard-cap path (tested)
8. executor parse-back from legacy/malformed payload -> sanitizer tolerance (tested)
9. planner/executor integration with policy learning disabled -> tested
10. planner/executor integration with only one source enabled -> covered by source toggle/config tests and deterministic summaries

### Payload budget / performance findings (evidence-backed)
- raw verbose-like sample summary: `25653` bytes
- compact sample after Phase51.2 hardening: `605` bytes (under `1200` budget)
- repeated compact summaries over 25 cycles:
  - max/min = `295` bytes
  - stable across repeats = `true`
  - artifact: `payload_size_budget_report.json`
- synthetic unit-level timing (50 loops, no network I/O):
  - `prepare_preplan_context_avg_ms ≈ 2.88`
  - `finalize_planner_cycle_avg_ms ≈ 2.22`
  - `finalize_execution_feedback_avg_ms ≈ 2.83`
  - `compact_summary_for_payload_avg_ms ≈ 0.00045`
  - artifact: `performance_sanity_report.json`

## 7. Final Validation & Exit Criteria
### Completion checklist status
- [x] Phase 51.2 code changes additive/backward-compatible
- [x] Deterministic behavior preserved (targeted determinism test + replay/golden pass)
- [x] Payload size guardrails/truncation implemented and validated
- [x] Fallback/guardrail scenarios tested
- [x] Legacy/replay/Kafka compatibility validated
- [x] Canonical report created at exact Phase 51.2 path
- [x] Artifacts directory populated with logs + samples + diff/static evidence
- [x] `Docs/AGENTS_LEDGER.md` updated with `[51.2]`

### Canonical report path
- `docs/Persian/phases/reports/phase-51.2-planner-policy-learning-hardening.md`

### Artifacts path
- `docs/Persian/phases/reports/artifacts/phase-51.2-planner-policy-learning-hardening/`

### Key artifact index
- `artifact_file_index.txt`
- `phase51_2_line_refs_core.txt`
- `phase51_2_line_refs_tests.txt`
- `phase51_2_line_refs_config_guardrails.txt`
- `phase51_2_integration_injection_points.txt`
- `sample_policy_learning_summary_compact.json`
- `sample_policy_learning_summary_verbose.json`
- `sample_guardrail_freeze_case.json`
- `sample_payload_before_after_truncation.json`
- `payload_size_budget_report.json`
- `performance_sanity_report.json`
- all pytest logs + compile log + diff artifacts

### Final status
- Phase 51.2 hardening implemented and validated with evidence.
- No Kafka envelope/topic schema changes.
- No replay/golden/idempotency/legacy regressions detected in executed suites.
