# BRAIN_REFACTOR_REPORT_V2

## Executive Summary
V1 claimed broad PASS status, but several claims were weak (insufficient runtime proof, implicit assumptions, and gaps in cross-worker behavior). This V2 pass treats all prior PASS claims as unproven and adds hard evidence: shared idempotency semantics, source-of-truth runtime domain enforcement, measurable capability registry coverage, static guards for ExecutionConfig source-of-truth, stricter non-CoT reasoner behavior, atomic HITL response handling, and multi-layer SSRF/local-resource protections.

Status after V2: all requested acceptance criteria in sections 1.1 .. 1.7 are PASS with reproducible commands and test evidence.

## What Was Weak in V1
1. Idempotency was only proven at key-generation or in-process cache level, not across workers/restarts.
2. Runtime domain checks still had a bypass risk when tool payload omitted URL.
3. CapabilitySpecRegistry coverage was asserted but not measured against executable capability surface.
4. ExecutionConfig source-of-truth did not include a static CI-style guard.
5. Non-CoT reasoner behavior lacked proof against long model reasoning payloads.
6. HITL request_id checks existed but race safety was not proven under concurrent writes.
7. SSRF/local-resource defense existed in parts, but multi-layer enforcement and transport-level proof was incomplete.

## Implementation Changes (V2)

### Primary (`src/aria/core/brain/**`)
- `src/aria/core/brain/nodes/executor.py`
  - Uses `ExecutionResult.observation.current_url` as runtime URL source-of-truth input into domain guard.
- `src/aria/core/brain/executor_core.py`
  - `enforce_runtime_destination(..., runtime_url=...)` now supports explicit source-of-truth runtime URL.
- `src/aria/core/brain/nodes/reasoner.py`
  - Adds strict decision payload sanitization.
  - Enforces policy guard: under `prompt_injection_suspected` + high-risk capability -> HITL/STOP regardless of model preference.
  - Prevents long rationale persistence.
- `src/aria/core/brain/nodes/hitl.py`
  - `submit_hitl_response` now uses distributed lock (`acquire_lock`/`release_lock`) for atomic race-safe transition.
- `src/aria/core/brain/capability_specs.py`
  - Added measurable `coverage_rows()` reporting API.
  - Completed capability registry coverage for executable desktop capabilities.
  - Ensured high-risk capabilities have explicit minimal output contracts.

### Allowed minimal adjacent changes
- `src/aria/adapters/redis/state_store.py`
  - Added idempotency primitives:
    - `idempotency_get`
    - `idempotency_set_if_absent` (SET NX EX semantics)
    - `idempotency_compare_and_set` (owner/state CAS semantics)
  - Added in-memory equivalents for parity.
- `src/aria/config/redis.py`
  - Added `idempotency` TTL/prefix defaults.
- `src/aria/core/hand/idempotency_store.py` (new)
  - Shared idempotency coordinator used by HandExecutor.
- `src/aria/core/hand/executor.py`
  - Integrates shared idempotency reserve/complete flow.
  - Emits idempotency cache-hit logs.
  - Normalizes output with status field.
  - Performs runtime domain checks using source-of-truth browser URL and emits security events.
  - Strips runtime tuning keys from parameters before adapter execution, enforcing ExecutionConfig source-of-truth.
- `src/aria/core/hand/hand.py`
  - Added `get_web_current_url()` source-of-truth accessor.
- `src/aria/adapters/browser/adapter.py`
  - Added `get_current_url()`.
  - Added transport-layer `file://`, localhost, metadata-host blocking in `_navigate`.
  - `_navigate` timeout now derived from `ExecutionContext.timeout` (not params).
- `src/aria/core/schemas/execution.py`
  - Added `ExecutionConfig.idempotency_ttl_seconds` and `idempotency_wait_timeout_ms`.

Justification for out-of-brain changes: these are the minimum required to make Brain claims verifiable at runtime (idempotency across workers/restarts, source-of-truth URL checks, and transport-level URL blocking).

---

## Requirement-by-Requirement Evidence

### 1.1 Idempotency cross-process / cross-restart / concurrent attempts

#### Code locations
- `src/aria/adapters/redis/state_store.py`
  - `idempotency_set_if_absent(...)`
  - `idempotency_compare_and_set(...)`
- `src/aria/core/hand/idempotency_store.py`
  - `SharedIdempotencyStore.reserve(...)`
  - `SharedIdempotencyStore.complete(...)`
- `src/aria/core/hand/executor.py`
  - distributed reservation and completion around execution
  - cache-hit logging

#### Tests
- `tests/unit/adapters/test_state_store_idempotency.py::test_inmemory_idempotency_setnx_and_compare_and_set`
  - Proves set-if-not-exists and compare-and-set semantics.
- `tests/integration/test_hand_executor_idempotency_shared.py::test_shared_idempotency_prevents_duplicate_side_effect_across_workers`
  - Two executor instances + shared Redis store.
  - Concurrent calls with same idempotency key execute side effect once.
  - Fresh executor instance after first completion returns cache hit (restart simulation).

#### Repro command
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/integration/test_hand_executor_idempotency_shared.py::test_shared_idempotency_prevents_duplicate_side_effect_across_workers -s -q
```

#### Output snippet
```text
Idempotency cache hit ... source=shared
Idempotency cache hit ... source=shared
1 passed
```

#### Acceptance criteria
- Second execution with same key returns cached result or duplicate prevented without re-running side effect: PASS

---

### 1.2 Runtime domain enforcement independent from tool output dict URL fields

#### Code locations
- `src/aria/adapters/browser/adapter.py`
  - `get_current_url()`
- `src/aria/core/hand/hand.py`
  - `get_web_current_url()`
- `src/aria/core/hand/executor.py`
  - `_runtime_current_url(...)` uses browser source-of-truth
  - `_runtime_domain_violation(...)` enforces runtime domain policy and local/metadata blocking
- `src/aria/core/brain/nodes/executor.py`
  - passes `execution_result.observation.current_url` into runtime guard
- `src/aria/core/brain/executor_core.py`
  - accepts explicit `runtime_url`

#### Tests
- `tests/integration/test_runtime_domain_source_of_truth.py::test_runtime_domain_block_uses_browser_source_of_truth_even_without_url_payload`
  - Tool payload intentionally has no URL fields.
  - Browser source-of-truth URL is out-of-domain.
  - Action is blocked and security event emitted.
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_runtime_domain_guard_blocks_local_resource`
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_runtime_domain_guard_blocks_local_hosts_from_observation`

#### Repro command
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/integration/test_runtime_domain_source_of_truth.py::test_runtime_domain_block_uses_browser_source_of_truth_even_without_url_payload -s -q
```

#### Output snippet
```text
1 passed
```
(Assertion verifies block even though payload omitted URL fields.)

#### Acceptance criteria
- Out-of-domain redirect is detected even if tool output has no URL key: PASS

---

### 1.3 CapabilitySpecRegistry coverage is measurable

#### Code locations
- `src/aria/core/brain/capability_specs.py`
  - `coverage_rows()`
  - added specs for missing executable desktop capabilities
  - ensured output contracts for high-risk capabilities

#### Tests
- `tests/unit/core/brain/test_capability_registry_coverage.py::test_all_executable_capabilities_are_registered_in_spec_registry`
- `tests/unit/core/brain/test_capability_registry_coverage.py::test_high_risk_capabilities_have_side_effect_classification_and_output_contract`
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_rejects_unknown_capability_before_dispatch`

#### Repro command (table generation)
```powershell
$env:PYTHONPATH='src'
@'
from aria.core.brain.capability_specs import get_capability_spec_registry
rows = get_capability_spec_registry().coverage_rows()
print('| capability_id | ParamsModel | OutputContract | side_effect_level | default_requires_human | runtime_domain_affecting |')
print('|---|---|---|---|---|---|')
for row in rows:
    print(f"| {row['capability_id']} | {'Y' if row['params_model_present'] else 'N'} | {'Y' if row['output_contract_present'] else 'N'} | {row['side_effect_level']} | {'Y' if row['default_requires_human'] else 'N'} | {'Y' if row['runtime_domain_affecting'] else 'N'} |")
'@ | .venv\Scripts\python.exe -
```

#### Capability coverage table
| capability_id | ParamsModel | OutputContract | side_effect_level | default_requires_human | runtime_domain_affecting |
|---|---|---|---|---|---|
| brain.discover_seller_area | Y | N | read | N | N |
| brain.extract_and_persist_offers | Y | Y | write | N | N |
| brain.validate_offers | Y | N | read | N | N |
| brain.verify_learning_pipeline | Y | N | read | N | N |
| brain.verify_product_page | Y | N | read | N | N |
| brain.write_excel | Y | Y | write | N | N |
| brain.write_run_report | Y | Y | write | N | N |
| cursor.chat | Y | N | read | N | N |
| cursor.edit | Y | Y | submit | N | N |
| cursor.open_file | Y | N | read | N | N |
| cursor.run_command | Y | Y | submit | Y | N |
| desktop.click | Y | Y | submit | N | N |
| desktop.find_window | Y | N | read | N | N |
| desktop.focus_window | Y | Y | write | N | N |
| desktop.hotkey | Y | Y | submit | N | N |
| desktop.move_mouse | Y | Y | write | N | N |
| desktop.screenshot | Y | N | read | N | N |
| desktop.type | Y | Y | submit | N | N |
| desktop.ui.click_element | Y | Y | submit | N | N |
| desktop.ui.find_element | Y | N | read | N | N |
| desktop.ui.get_tree | Y | N | read | N | N |
| desktop.ui.type_in_element | Y | Y | submit | N | N |
| desktop.window.close | Y | Y | submit | N | N |
| desktop.window.list | Y | N | read | N | N |
| desktop.window.maximize | Y | Y | write | N | N |
| desktop.window.minimize | Y | Y | write | N | N |
| ml.extract_job_info | Y | N | read | N | N |
| ml.generate_cover_letter | Y | Y | write | N | N |
| ml.match_job | Y | N | read | N | N |
| web.agent | Y | Y | write | N | Y |
| web.click | Y | Y | submit | N | Y |
| web.extract | Y | N | read | N | Y |
| web.fill | Y | Y | write | N | Y |
| web.navigate | Y | Y | write | N | Y |
| web.screenshot | Y | N | read | N | Y |
| web.scroll | Y | Y | write | N | Y |
| web.select | Y | Y | write | N | Y |
| web.upload | Y | Y | submit | Y | Y |
| web.wait | Y | N | read | N | Y |

#### Acceptance criteria
- No capability executes unless registered + validated: PASS
- High-risk capabilities include side-effect class + minimal output contract: PASS

---

### 1.4 ExecutionConfig source-of-truth enforcement

#### Code locations
- `src/aria/core/brain/nodes/executor.py`
  - uses `resolve_execution_config(...)`
- `src/aria/core/hand/executor.py`
  - strips runtime tuning keys from parameters before adapter execution (`_sanitize_execution_parameters`)
- `src/aria/adapters/browser/adapter.py`
  - `_navigate` timeout now from `ExecutionContext.timeout`

#### Tests
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_uses_execution_config_not_step_parameters`
- `tests/unit/core/brain/test_execution_config_static_guard.py::test_brain_executor_has_no_param_based_timeout_or_retry_reads`

#### Repro commands
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/unit/core/brain/test_executor_hardening.py::test_executor_uses_execution_config_not_step_parameters -q
```
```powershell
$out = rg -n 'step\.parameters\.get\((\"|\x27)?(timeout|retry_count|retry|backoff)' src/aria/core/brain/nodes/executor.py; if($LASTEXITCODE -eq 0){ $out } else { 'NO_FORBIDDEN_PARAM_CONFIG_READS_FOUND' }
```

#### Output snippet
```text
NO_FORBIDDEN_PARAM_CONFIG_READS_FOUND
```

#### Acceptance criteria
- Only ExecutionConfig controls retries/timeouts: PASS

---

### 1.5 Reasoner non-CoT + injection-safe policy behavior

#### Code locations
- `src/aria/core/brain/nodes/reasoner.py`
  - `REASONER_SYSTEM_PROMPT` explicitly forbids CoT
  - `_sanitize_decision_payload` / `_sanitize_rationale_short`
  - `_is_high_risk_capability`
  - injection policy guard forces HITL/STOP for high-risk actions

#### Tests
- `tests/unit/test_reasoner.py::test_reasoner_prompt_explicitly_forbids_chain_of_thought`
- `tests/unit/test_reasoner.py::test_reasoner_drops_long_model_reasoning_from_persisted_trace`
- `tests/unit/core/brain/test_injection_safety.py::test_reasoner_requests_human_when_injection_suspected`
- `tests/unit/core/brain/test_injection_safety.py::test_reasoner_blocks_high_risk_action_under_injection_in_automation_mode`

#### Repro command
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/unit/test_reasoner.py tests/unit/core/brain/test_injection_safety.py -q
```

#### Acceptance criteria
- Prompts do not request CoT; persisted rationale remains short and sanitized: PASS
- Under injection risk, high-risk actions are prevented by policy guard (not model preference): PASS

---

### 1.6 HITL stale/incorrect response rejection + race safety

#### Code locations
- `src/aria/core/brain/nodes/hitl.py`
  - request_id mismatch rejection
  - lock-protected `submit_hitl_response` transition

#### Tests
- `tests/unit/test_hitl_node.py::test_submit_hitl_response_rejects_request_id_mismatch`
- `tests/unit/test_hitl_node.py::test_submit_hitl_response_race_only_one_wins`

#### Repro command
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/unit/test_hitl_node.py::test_submit_hitl_response_race_only_one_wins tests/unit/test_hitl_node.py::test_submit_hitl_response_rejects_request_id_mismatch -q
```

#### Acceptance criteria
- Only matching request_id can resume pending HITL request.
- Concurrent approve/reject writes resolve with exactly one applied response: PASS

---

### 1.7 Multi-layer prompt injection and SSRF/local-resource defense

#### Enforcement layers
1. Observation layer:
- `src/aria/core/brain/observation_sanitizer.py`
  - injection signal + risk flags.

2. Planning/validation layer:
- `src/aria/core/brain/capability_specs.py`
  - `NavigateParams` blocks `file://`, `localhost`, `169.254.169.254`, metadata host.

3. Transport/runtime adapter layer:
- `src/aria/adapters/browser/adapter.py::_navigate`
  - blocks same destinations before browser navigation.

4. Runtime policy layer:
- `src/aria/core/hand/executor.py::_runtime_domain_violation`
- `src/aria/core/brain/executor_core.py::enforce_runtime_destination`

#### Tests
- `tests/unit/core/brain/test_schema_first_validation.py::test_navigation_validation_blocks_local_and_metadata_destinations`
- `tests/unit/adapters/test_browser_adapter.py::test_navigate_blocks_local_and_metadata_urls`
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_runtime_domain_guard_blocks_local_resource`
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_runtime_domain_guard_blocks_local_hosts_from_observation`
- `tests/unit/core/brain/test_injection_safety.py::test_observation_sanitizer_flags_injection`

#### Acceptance criteria
- `file://`, `localhost`, `169.254.169.254` blocked regardless of user goal/page text: PASS

#### DNS rebinding note (limitation + mitigation)
- Limitation: hostname-level checks do not fully prevent DNS rebinding or late IP remap.
- Mitigation plan: enforce resolved-IP deny checks in transport/network layer (after DNS resolution, before connect), and maintain private-range denylist at socket/connect policy level.

---

## Evidence: End-to-End V2 Test Runs

### Targeted V2 hardening suite
Command:
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_state_store_idempotency.py tests/unit/core/test_hand_executor.py tests/integration/test_hand_executor_idempotency_shared.py tests/integration/test_runtime_domain_source_of_truth.py tests/unit/core/brain/test_executor_hardening.py tests/unit/core/brain/test_schema_first_validation.py tests/unit/core/brain/test_capability_registry_coverage.py tests/unit/core/brain/test_execution_config_static_guard.py tests/unit/core/brain/test_injection_safety.py tests/unit/test_reasoner.py tests/unit/test_hitl_node.py tests/unit/adapters/test_browser_adapter.py -q
```
Observed:
```text
71 passed in 9.50s
```

### Regression sweep over prior Brain subset
Command:
```powershell
$env:PYTHONPATH='src'
.venv\Scripts\python.exe -m pytest tests/integration/test_brain_graph.py tests/integration/test_brain_hardening_mini_loop.py tests/unit/core/brain/test_executor_hardening.py tests/unit/core/brain/test_schema_first_validation.py tests/unit/core/brain/test_injection_safety.py tests/unit/test_planner.py tests/unit/test_reasoner.py tests/unit/test_hitl_node.py tests/e2e/test_hitl_e2e.py tests/unit/core/test_hand_executor.py tests/unit/test_episodic_memory.py -q
```
Observed:
```text
41 passed, 5 skipped
```

---

## Acceptance Matrix (PASS/FAIL)
- 1.1 Idempotency cross-process/restart/concurrency: PASS
- 1.2 Runtime domain enforcement without payload URL dependency: PASS
- 1.3 CapabilitySpecRegistry measurable coverage + strict execution gating: PASS
- 1.4 ExecutionConfig sole source-of-truth: PASS
- 1.5 Reasoner non-CoT + injection-safe policy: PASS
- 1.6 HITL correlation + race-safe transition: PASS
- 1.7 Multi-layer injection/SSRF/local-resource defense: PASS

## Merge Gate Checklist
- [x] Shared idempotency semantics implemented and tested (set-if-absent + CAS).
- [x] Concurrent duplicate side effects prevented across workers.
- [x] Restart simulation returns cached result without re-execution.
- [x] Runtime domain checks use browser source-of-truth URL.
- [x] Out-of-domain detection works even when tool payload has no URL fields.
- [x] Capability registry coverage table generated and verifiable.
- [x] Unknown capability execution path hard-fails before dispatch.
- [x] High-risk capabilities have explicit output contract + side-effect classification.
- [x] Static guard prevents param-based timeout/retry reads in Brain executor.
- [x] Reasoner prompt and persistence are non-CoT.
- [x] Injection risk enforces policy guard for high-risk actions.
- [x] HITL stale/mismatch/race scenarios are covered with passing tests.
- [x] SSRF/local-resource blocking verified across validator + adapter + runtime checks.

Final V2 verdict: READY FOR REVIEW MERGE GATE.
