# HAND_HARDENING_REPORT

## 1) Executive Summary
This pass hardens `Hand` as the deterministic execution boundary between Brain decisions and real-world side effects.

Implemented outcomes:
- Canonical execution contracts are now explicit and reusable at Hand boundary (`contracts.py`) with normalized `ExecutionResult` generation.
- Retry ownership is centralized in `HandExecutor`; hidden retries in `Hand`/browser navigation were removed.
- Shared idempotency is modularized (`core/hand/idempotency/*`) with CAS + TTL semantics and cross-worker dedupe behavior preserved.
- Runtime SSRF/domain safety is enforced in layered form (guard modules + browser source-of-truth checks + executor defense-in-depth).
- Windows reliability now consumes real action parameters, supports scoped/ambiguous UIRef handling, and applies stabilization hooks.
- Untrusted observation sanitization is added at Hand boundary with risk flagging + telemetry.
- Evidence-grade tests were added (unit/integration/e2e-ish) and executed with reproducible commands.

Primary risks mitigated:
- duplicate side effects during retries/workers,
- out-of-domain/runtime redirect bypass,
- local/metadata/SSRF destinations,
- trust checks ignoring real params in Windows flows,
- hidden retries causing nondeterministic behavior.

---

## 2) What Hand Does
`Hand` is the execution boundary. It receives validated intent/capability requests and performs deterministic, policy-enforced execution against adapters (browser/desktop/cursor/ml).

Inputs from Brain:
- `CapabilityCall` with canonical `ExecutionContext` + `ExecutionConfig`.

Outputs to Brain:
- normalized `ExecutionResult` + `ExecutionError` taxonomy + `Observation`.

Trust boundary:
- all web content/tool outputs are treated as untrusted at Hand runtime;
- Hand applies safety guards (SSRF/domain/prompt-injection signalization) regardless of user goal text.

---

## 3) Architecture
### 3.1 Module Layout
```text
src/aria/core/hand/
  contracts.py
  executor.py
  hand.py
  observation_sanitizer.py
  telemetry.py
  guards/
    ssrf_guard.py
    domain_guard.py
    desktop_guard.py
  idempotency/
    store.py
    redis_store.py
    memory_store.py
  idempotency_store.py        (facade)
  windows/
    reliability.py
    state_manager.py
    action_executor.py
    uiref_resolver.py
```

### 3.2 Execution Pipeline
```text
CapabilityCall
  -> preflight permissions
  -> desktop guard / trust gate
  -> idempotency reserve (IN_PROGRESS)
  -> execute (single attempt in adapter, retries owned by HandExecutor)
  -> source-of-truth runtime URL capture
  -> SSRF + domain runtime guard
  -> untrusted observation sanitization
  -> normalize ExecutionResult
  -> idempotency complete (COMPLETED/FAILED)
  -> telemetry/events with correlation IDs
```

---

## 4) Threat Model
- Prompt injection:
  - untrusted output scanning (`ObservationSanitizer`) marks `prompt_injection_suspected`.
  - runtime blocking still policy/guard-driven, not content-driven.
- SSRF and metadata endpoints:
  - blocked in `SSRFGuard` and browser runtime checks (`file://`, loopback, metadata IP, private ranges).
- Out-of-domain redirect:
  - enforced using source-of-truth page URL (`BrowserAdapter.get_current_url()` + runtime guard).
- Duplicate side effects via retries/workers:
  - idempotency reserve + CAS completion + shared backend path.
- Desktop misclick/focus hijack:
  - scoped resolver + ambiguity -> requires human; stabilization hooks in reliability/state manager.

Known limitation:
- DNS rebinding is not fully solved at application layer alone.
  - Mitigation path: add transport/network egress allowlisting at infra/firewall layer + DNS pinning in adapter transport policy.

---

## 5) Requirement Mapping (PASS/FAIL with Evidence)

## 5.1 Contract & Correctness
### R-3.1 Unify execution contracts
- Status: PASS
- Code:
  - `src/aria/core/hand/contracts.py`
  - `src/aria/core/hand/hand.py` (`execute_call`)
  - `src/aria/core/hand/__init__.py`
  - `src/aria/core/hand/capability.py`
- Tests:
  - `tests/unit/core/test_hand_contract_guards.py::test_no_execution_context_redefined_in_hand_layer`
- Repro:
  - `set PYTHONPATH=src`
  - `.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py -q`
- Evidence snippet:
  - `3 passed`

### R-3.2 Retry ownership single-owner
- Status: PASS
- Code:
  - `src/aria/core/hand/hand.py` (`execute_with_retry` now compatibility one-attempt wrapper)
  - `src/aria/core/hand/executor.py` (`_execute_with_retries`, `_resolve_retry_attempts`, `_is_retryable`)
  - `src/aria/adapters/browser/adapter.py` (`_navigate` single-attempt, removed hidden loop)
- Tests:
  - `tests/unit/core/test_hand_contract_guards.py::test_hand_execute_with_retry_has_no_hidden_loop`
  - `tests/integration/test_hand_executor_idempotency_shared.py`

### R-3.3 Shared idempotency across workers/restarts
- Status: PASS
- Code:
  - `src/aria/core/hand/idempotency/store.py`
  - `src/aria/core/hand/idempotency/redis_store.py`
  - `src/aria/core/hand/idempotency/memory_store.py`
  - `src/aria/core/hand/idempotency_store.py`
- Tests:
  - `tests/unit/core/hand/idempotency/test_store_semantics.py`
  - `tests/integration/test_hand_executor_idempotency_shared.py`
- Repro:
  - `set PYTHONPATH=src`
  - `.venv\Scripts\python.exe -m pytest tests/integration/test_hand_executor_idempotency_shared.py -q -s`
- Evidence snippet:
  - `Idempotency cache hit ... source=shared`
  - test result: `1 passed`

## 5.2 Hard Safety
### R-3.4 Runtime domain enforcement via source-of-truth
- Status: PASS
- Code:
  - `src/aria/adapters/browser/adapter.py` (`get_current_url`, `_post_action_runtime_guard`)
  - `src/aria/core/hand/executor.py` (`_runtime_current_url`, `_apply_runtime_guards`)
  - `src/aria/core/hand/guards/domain_guard.py`
- Tests:
  - `tests/integration/test_runtime_domain_source_of_truth.py`
  - `tests/e2e/test_hand_runtime_domain_guard.py`

### R-3.5 SSRF/local/metadata layered protection
- Status: PASS
- Code:
  - `src/aria/core/hand/guards/ssrf_guard.py`
  - `src/aria/adapters/browser/adapter.py` (`_navigate` + post-action checks)
  - `src/aria/core/hand/executor.py` (runtime guard path)
- Tests:
  - `tests/unit/core/hand/guards/test_ssrf_guard.py`
  - `tests/unit/adapters/test_browser_adapter.py::test_navigate_blocks_local_and_metadata_urls`

### R-3.6 Prompt injection boundary hardening
- Status: PASS
- Code:
  - `src/aria/core/hand/observation_sanitizer.py`
  - `src/aria/core/hand/executor.py` (`_apply_runtime_guards` -> sanitization + security telemetry)
- Tests:
  - `tests/unit/core/hand/test_untrusted_content_guard.py`

## 5.3 Desktop/Windows Reliability
### R-4.1 Scoped UIRef + ambiguity handling
- Status: PASS
- Code:
  - `src/aria/core/hand/windows/uiref_resolver.py` (`scope`, `requires_human`, `candidates`, confidence cache/ttl)
- Tests:
  - `tests/unit/core/hand/windows/test_uiref_ambiguity.py`

### R-4.2 Deterministic verification/stabilization
- Status: PASS
- Code:
  - `src/aria/core/hand/windows/action_executor.py` (click/type verification hooks)
  - `src/aria/core/hand/windows/state_manager.py` (foreground/idle)
  - `src/aria/core/hand/windows/reliability.py` (stabilization pre/post)
- Tests:
  - `tests/integration/test_hand_desktop_stabilization.py`

### R-4.3 ReliabilityGuard uses real params
- Status: PASS
- Code:
  - `src/aria/core/hand/windows/reliability.py` (`parameters` passed into trust check)
  - `src/aria/core/hand/executor.py` (`parameters` passed into `reliable_action`)
- Tests:
  - `tests/unit/core/hand/windows/test_reliability_guard_params.py`

## 5.4 Telemetry
### R-7 Correlation-safe telemetry
- Status: PASS
- Code:
  - `src/aria/core/hand/telemetry.py`
  - `src/aria/core/hand/executor.py` (uses telemetry helper)
- Tests:
  - `tests/unit/core/hand/test_telemetry.py`

---

## 6) Capability Safety Matrix
| capability_id | side_effect_level | default_requires_human | domain-affecting | blocked destinations apply | idempotency enforced | post-action verification |
|---|---|---:|:---:|:---:|:---:|---|
| web.navigate | write | False | Y | Y | Y | runtime URL check |
| web.click | submit | False | Y | Y | Y | runtime URL check |
| web.fill | write | False | Y | Y | Y | runtime URL check (if URL changed) |
| web.select | write | False | Y | Y | Y | runtime URL check |
| web.upload | submit | True | Y | Y | Y | runtime URL check |
| web.extract | read | False | Y | Y | Y | observation sanitization |
| web.screenshot | read | False | Y | Y | Y | observation metadata |
| web.scroll | write | False | Y | Y | Y | runtime URL check (if changed) |
| web.wait | read | False | Y | Y | Y | runtime URL check (if changed) |
| web.agent | write | False | Y | Y | Y | runtime URL check + fallback safety gate |
| desktop.click | submit | False | N | N | Y | focus/idle via reliability guard |
| desktop.type | submit | False | N | N | Y | typed value verification |
| desktop.hotkey | submit | False | N | N | Y | desktop guard (dangerous combo block) |
| desktop.window.close | submit | False | N | N | Y | desktop guard requires human |
| desktop.window.list | read | False | N | N | Y | read-only inspection |
| desktop.ui.find_element | read | False | N | N | Y | scoped UIRef resolution |
| desktop.ui.click_element | submit | False | N | N | Y | scoped UIRef + ambiguity guard |
| desktop.ui.type_in_element | submit | False | N | N | Y | scoped UIRef + value verification |
| cursor.run_command | submit | True | N | N | Y | trust + permission preflight |
| ml.match_job | read | False | N | N | Y | deterministic adapter result normalization |

---

## 7) Repro Commands & Outputs

Run from repo root (`D:\Projects\WorkFinder`):

```powershell
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand -q
.\.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_browser_adapter.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hand_executor_idempotency_shared.py tests/integration/test_runtime_domain_source_of_truth.py tests/integration/test_hand_desktop_stabilization.py -q
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests/e2e/test_hand_runtime_domain_guard.py -q -m e2e
```

Observed output summary:
- unit contract guards: `3 passed`
- unit core hand package: `19 passed`
- browser adapter unit: `32 passed`
- integration targeted: `3 passed`
- e2e-ish runtime domain guard: `1 passed`

Sample log evidence:
- `Idempotency cache hit ... source=shared`
- runtime domain policy decision emitted on out-of-domain URL.

---

## 8) Behavior Changes
- `Hand.execute_with_retry(...)` no longer performs internal retry loops; retries are HandExecutor-owned.
- Browser fallback to `browser-use` is now blocked when failure is safety-related (`safety_decision` present), preventing policy bypass.
- `Hand.execute(...)` now preserves extra context keys inside `ExecutionContext.metadata` to avoid losing runtime enforcement inputs.

Backward compatibility:
- Existing `Hand.execute(...)` signature remains unchanged.
- `Hand.execute_call(call)` added as canonical path.

---

## 9) Merge Gate Checklist
- [x] No duplicate `ExecutionContext` definition in Hand layer.
- [x] No Hand-orchestration timeout/retry reads from `parameters`.
- [x] Adapter hidden retry loop removed from browser navigate path.
- [x] Idempotency has CAS + TTL semantics and cross-worker dedupe evidence.
- [x] Runtime domain checks use source-of-truth URL (not output dict only).
- [x] SSRF/local/metadata destinations blocked.
- [x] Untrusted observation sanitization and risk flagging present.
- [x] Windows trust check consumes real parameters.
- [x] Ambiguous desktop/UIRef path returns requires-human semantics.
- [x] Correlation IDs included in Hand telemetry.
- [x] Unit + integration + e2e-ish targeted tests pass with reproducible commands.

