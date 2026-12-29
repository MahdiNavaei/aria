# فاز ۴۶ — موتور Observable State Diff (Multi-Channel Runtime Observation & State Diff)

## وضعیت اجرا
- وضعیت: `COMPLETED (Phase46 scope)`
- نوع تغییر: `Additive / Backward-Compatible / Data-Only`
- تاریخ اجرا: `2026-02-24`
- مسیر گزارش: `docs/Persian/phases/reports/phase-46-observable-state-diff-engine.md`
- مسیر شواهد: `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/`

## 1) Baseline summary (قبل از Phase46)

قبل از این فاز، ARIA لایه‌های زیر را داشت:
- Phase43: `semantic_success` و semantic annotations
- Phase44: `unified_failure_type`
- Phase45: `structured_observation`, `structure_representation`, `inferred_schema`, `drift_report`

اما هنوز یک شکاف مهم وجود داشت:
- سیستم می‌توانست semantic/unified/structural classification انجام دهد، اما **گزارش صریح و deterministic از "اثر قابل مشاهده اکشن روی محیط"** نداشت.
- یعنی pre/post observable state به‌صورت first-class در قرارداد runtime ذخیره نمی‌شد.

Phase46 این شکاف را با `StateSnapshot` + `StateDiffReport` پر می‌کند.

## 2) Architecture (Text Diagram)

### معماری جدید (additive-only)
ماژول‌های جدید:
- `src/aria/core/brain/state_capture.py`
- `src/aria/core/brain/state_diff.py`

### Flow (text)
```text
Before capability execution
  -> capture_state(pre_context) -> pre_action_state

Capability executes (unchanged runtime behavior)
  -> ExecutionResult
  -> semantic/unified/structural/schema annotations (existing + Phase45)

After execution annotation
  -> capture_state(post_context) -> post_action_state
  -> diff_states(pre_action_state, post_action_state) -> state_diff_report
  -> attach to ExecutionResult
  -> attach to ExecutionRecord (ExecutionHistory)
  -> merge into payload.result (additive)

Planner/replan/policy/trust/exploration remain unchanged
```

### Runtime integration points (ExecutorNode)
ارجاعات:
- Hand path:
  - `src/aria/core/brain/nodes/executor.py:778`
  - `src/aria/core/brain/nodes/executor.py:784`
  - `src/aria/core/brain/nodes/executor.py:814`
- `brain.*` path:
  - `src/aria/core/brain/nodes/executor.py:1269`
  - `src/aria/core/brain/nodes/executor.py:1284`
  - `src/aria/core/brain/nodes/executor.py:1311`
  - `src/aria/core/brain/nodes/executor.py:1352`
  - `src/aria/core/brain/nodes/executor.py:1379`
- validation synthetic path:
  - `src/aria/core/brain/nodes/executor.py:2025`
  - `src/aria/core/brain/nodes/executor.py:2056`
- helperها:
  - `src/aria/core/brain/nodes/executor.py:2145`
  - `src/aria/core/brain/nodes/executor.py:2168`
  - `src/aria/core/brain/nodes/executor.py:2180`
  - `src/aria/core/brain/nodes/executor.py:2208`

## 3) Snapshot model definitions

### Contract extensions (Execution schemas)
ارجاع:
- `src/aria/core/schemas/execution.py:198`
- `src/aria/core/schemas/execution.py:210`
- `src/aria/core/schemas/execution.py:223`
- `src/aria/core/schemas/execution.py:234`
- `src/aria/core/schemas/execution.py:244`
- `src/aria/core/schemas/execution.py:255`
- `src/aria/core/schemas/execution.py:266`
- `src/aria/core/schemas/execution.py:278`
- `src/aria/core/schemas/execution.py:288`
- `src/aria/core/schemas/execution.py:298`
- `src/aria/core/schemas/execution.py:307`
- `src/aria/core/schemas/execution.py:317`

### Snapshot models
- `StateSnapshot` (base, domain-agnostic)
  - `domain`
  - `snapshot_type`
  - `state_fingerprint`
  - `primary_signature`
  - `visible_content_hash`
  - `affordance_signature`
  - `metadata`

- `WebStateSnapshot`
  - `url`, `title`, `frame_signature`
  - `dom_tree_signature`, `dom_topology_hash`
  - `network_signature`, `network_response_signature`

- `UIStateSnapshot`
  - `window_title`
  - `ui_tree_signature`, `control_hierarchy_signature`
  - `control_count`, `label_hash`

- `DocStateSnapshot`
  - `outline_signature`, `section_signature`
  - `body_structure_hash`, `section_count`

- `CLIStateSnapshot`
  - `stdout_hash`, `stderr_hash`
  - `token_pattern_signature`, `structured_parse_signature`
  - `exit_code`

- `APIStateSnapshot`
  - `status_code`
  - `json_schema_signature`
  - `payload_entity_signature`
  - `payload_hash`
  - `entity_count`

### ExecutionResult additive fields
ارجاع:
- `src/aria/core/schemas/execution.py:350`
- `src/aria/core/schemas/execution.py:351`
- `src/aria/core/schemas/execution.py:352`

فیلدهای جدید:
- `pre_action_state`
- `post_action_state`
- `state_diff_report`

## 4) Diff model definitions

### State diff contracts
مدل‌ها در:
- `src/aria/core/schemas/execution.py:266`
- `src/aria/core/schemas/execution.py:278`
- `src/aria/core/schemas/execution.py:288`
- `src/aria/core/schemas/execution.py:298`
- `src/aria/core/schemas/execution.py:307`
- `src/aria/core/schemas/execution.py:317`

### Base `StateDiffReport`
فیلدهای الزامی فاز ۴۶:
- `effect_occurred`
- `changes`
- `domain_hint`
- `diff_fingerprint`

فیلدهای اضافی (additive):
- `diff_type`
- `significance_score`
- `summary`

### Domain-specific diffs
- `WebStateDiff`:
  - `dom_topology_changed`
  - `network_changed`
  - `visible_content_changed`
  - `affordance_changed`
- `UIStateDiff`:
  - `controls_changed`
  - `labels_changed`
  - `hierarchy_changed`
  - `affordance_changed`
- `DocStateDiff`:
  - `outline_changed`
  - `sections_changed`
  - `body_structure_changed`
- `CLIStateDiff`:
  - `stdout_changed`
  - `stderr_changed`
  - `exit_code_changed`
  - `semantic_structure_changed`
- `APIStateDiff`:
  - `status_code_changed`
  - `schema_changed`
  - `entity_count_changed`
  - `payload_changed`

## 5) Engine API definitions (pure, deterministic)

### `state_capture.py`
ارجاع:
- `src/aria/core/brain/state_capture.py:22` → `capture_state(...)`
- `src/aria/core/brain/state_capture.py:53` → `capture_web_state(...)`
- `src/aria/core/brain/state_capture.py:134` → `capture_ui_state(...)`
- `src/aria/core/brain/state_capture.py:169` → `capture_doc_state(...)`
- `src/aria/core/brain/state_capture.py:197` → `capture_cli_state(...)`
- `src/aria/core/brain/state_capture.py:228` → `capture_api_state(...)`

ویژگی‌ها:
- pure
- deterministic hashing/canonicalization
- بدون I/O / بدون network
- از runtime payload/context موجود snapshot می‌سازد

### `state_diff.py`
ارجاع:
- `src/aria/core/brain/state_diff.py:25` → `diff_states(...)`
- `src/aria/core/brain/state_diff.py:46` → `diff_web_state(...)`
- `src/aria/core/brain/state_diff.py:87` → `diff_ui_state(...)`
- `src/aria/core/brain/state_diff.py:128` → `diff_doc_state(...)`
- `src/aria/core/brain/state_diff.py:157` → `diff_cli_state(...)`
- `src/aria/core/brain/state_diff.py:193` → `diff_api_state(...)`

ویژگی‌ها:
- dispatch deterministic بر اساس domain
- `effect_occurred` rule-based
- significance scoring bounded (0..1)
- `diff_fingerprint` deterministic

## 6) Runtime integration details (Executor + History)

### قبل از اجرای اکشن
`pre_action_state` capture می‌شود:
- `src/aria/core/brain/nodes/executor.py:2145`

### بعد از اجرای capability
`post_action_state` capture و `state_diff_report` تولید می‌شود:
- `src/aria/core/brain/nodes/executor.py:2180`
- `src/aria/core/brain/nodes/executor.py:2208`

### ذخیره در ExecutionHistory
`ExecutionRecord.state_diff_report` اضافه شد:
- `src/aria/core/brain/state.py:96`

و در helper diff annotation attach می‌شود:
- `src/aria/core/brain/nodes/executor.py:2231`
- `src/aria/core/brain/nodes/executor.py:2234`

### Payload propagation (Kafka payload.result additive)
merge در:
- `src/aria/core/brain/nodes/executor.py:2531`
- `src/aria/core/brain/nodes/executor.py:2537`
- `src/aria/core/brain/nodes/executor.py:2543`

### Learning record propagation (additive summaries)
- hand path `action_correlation` summary:
  - `src/aria/core/brain/nodes/executor.py:870`
  - `src/aria/core/brain/nodes/executor.py:875`
- `capability_outcome` summary:
  - `src/aria/core/brain/nodes/executor.py:2582`
  - `src/aria/core/brain/nodes/executor.py:2583`
  - `src/aria/core/brain/nodes/executor.py:2584`

## 7) Domain coverage matrix

| Domain | Snapshot source (runtime context) | Diff dimensions | Covered by tests |
|---|---|---|---|
| Web | result + observation (URL/title/UI refs/status/headers) | DOM topology, network signature, visible content, affordance | Yes |
| Windows UI | controls/ui tree + window title | control additions/removals, labels, hierarchy, affordance | Yes |
| Document | sections/headings/content | outline, sections, body structure | Yes |
| CLI | stdout/stderr/exit code/rows | token pattern, semantic structure, exit code significance | Yes |
| Vendor API | status + JSON payload | schema diff, entity count diff, payload change | Yes |

نمونه snapshot/diffهای cross-domain:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/state_snapshot_diff_samples_phase46.json`

## 8) Test results & logs

### 8.1 Core state-diff + structural/semantic/unified/executor/contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/pytest_state_diff_core.log`

نتیجه:
- `50 passed`

پوشش:
- deterministic snapshot/diff outputs
- domain-specific diffs (web/ui/document/cli/api)
- effect detection rules (no-change / trivial / structural)
- ExecutionHistory serialization/deserialization with `state_diff_report`
- Executor runtime propagation (`pre_action_state`, `post_action_state`, `state_diff_report`)
- backward compatibility defaults for hand contract
- Phase43/44/45 regression compatibility

ارجاع تست‌ها:
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:9`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:30`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:53`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:72`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:86`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:100`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:115`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:122`
- `tests/unit/core/brain/test_observable_state_diff_phase46.py:130`
- `tests/unit/core/brain/test_executor_hardening.py:428`
- `tests/unit/core/brain/test_executor_hardening.py:524`
- `tests/unit/core/hand/test_contracts_state_diff_phase46.py:8`

### 8.2 Idempotency / telemetry / adapter / evidence contracts
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/pytest_idempotency_kafka_contracts.log`

نتیجه:
- `7 passed`

### 8.3 Deterministic replay + golden traces
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/pytest_replay_golden.log`

نتیجه:
- `9 passed`

### 8.4 Legacy consumers compatibility
لاگ:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/pytest_legacy_consumers.log`

نتیجه:
- `2 passed`

## 9) Determinism & replay results

### Deterministic snapshot/diff
- `capture_state(...)` و `diff_states(...)` pure و deterministic هستند
- JSON canonicalization + sorted keys + SHA256 fingerprints استفاده می‌شود
- تست deterministic:
  - `tests/unit/core/brain/test_observable_state_diff_phase46.py:9`

### Replay hashing
- replay hashing unchanged (فایل‌های replay engine untouched)
- شواهد:
  - `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/pytest_replay_golden.log`

## 10) Kafka contract safety

### Envelope/topic schema unchanged
فایل‌های envelope/topic mapping تغییر نکردند:
- `src/aria/models/events/envelope.py`
- `src/aria/core/events/envelope_contract.py`
- `src/aria/adapters/kafka/event_bus.py`

شاهد:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/git_diff_event_contract_paths.txt` (خالی)

### Payload growth is additive-only
فیلدهای جدید فقط داخل `payload.result` قرار می‌گیرند:
- `pre_action_state`
- `post_action_state`
- `state_diff_report`

نمونه before/after:
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/brain_step_completed_payload_before_after_sample.json`

## 11) Static impact analysis

### Contract / callsite impact
- ExecutionResult callsites inventory:
  - `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/static_impact_executionresult_callsites.txt`
- Adapter execute inventory (state producers surface):
  - `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/static_adapter_execute_inventory.txt`
- Contract model line references:
  - `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/phase46_contract_model_lines.txt`
- Executor injection points:
  - `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/phase46_executor_injection_points.txt`

## 12) Risk assessment

### ریسک‌های کنترل‌شده
1. **Payload size growth**
- سه فیلد جدید state snapshot/diff به `result` اضافه می‌شوند.
- کنترل‌شده با snapshotهای hash/signature-based و metadata محدود.

2. **False positive effect detection**
- `effect_occurred` بر اساس signatures + domain semantics تعریف شد، نه بر اساس متن خام فقط.
- trivial change و structural change با significance متفاوت category می‌گیرند.

3. **Legacy consumer parse drift**
- همه فیلدها optional/additive هستند.
- تست‌های legacy consumer پاس شدند.

4. **Planner behavior drift**
- planner/replan/exploration/trust/policy wall untouched.

### موارد عمداً خارج از scope
- capture واقعی از page/app/document objectهای live (این فاز فقط data-only و بدون side-effect است)
- تغییر logic تصمیم‌گیری planner بر اساس `state_diff_report`
- تغییر unified failure classifier policy بر مبنای state diff

## 13) What is NOT changed (intentional)

این فاز عمداً تغییر نمی‌دهد:
- planner decision policy
- planner replan logic
- exploration logic
- trust gate logic
- policy wall logic
- Kafka envelope schema / topic mapping
- idempotency semantics
- semantic outcome rules (Phase43)
- unified failure mapping policy (Phase44)
- structural intelligence rules (Phase45) مگر coexistence/additive propagation

## 14) Diff / evidence artifacts

- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/git_diff_stat_phase46.txt`
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/git_diff_phase46.patch`
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/phase46_git_status_subset.txt`
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/phase46_touched_files.txt`
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/git_head.txt`
- `docs/Persian/phases/reports/artifacts/phase-46-observable-state-diff-engine/git_status_short.txt`

## نتیجه نهایی Phase46

فاز ۴۶ با موفقیت در scope تعریف‌شده اجرا شد:
- Observable State Diff Engine به‌صورت pure و deterministic اضافه شد
- snapshot/diff contracts برای ۵ domain تعریف و پیاده‌سازی شدند
- `ExecutionResult` و `ExecutionHistory` به‌صورت additive گسترش یافتند
- runtime integration در `ExecutorNode` انجام شد بدون تغییر behavior planner/policy/trust/exploration
- replay hashing / kafka compatibility / idempotency / legacy consumers حفظ شدند

