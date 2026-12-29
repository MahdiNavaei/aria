# HAND_HARDENING_REPORT_V2

Generated: 2026-02-21

## 1) Executive Summary

V1 had correct direction but overclaimed certainty in 4 places:
- Hand still had reachable/partially reachable agentic browser code paths.
- URL validation was not consistently canonicalized across all checks.
- Evidence requirements (redirect chain + evidence pack) were not proven with dedicated integration tests.
- Static guard coverage for LLM/retry drift was incomplete.

V2 closes those gaps with code and evidence:
- Hand browser boundary now disables agent loops and natural-language execution path.
- URL checks are parse-once canonicalized (`UrlCanonicalizer`) and reused by SSRF/domain guards.
- HandExecutor returns structured evidence packs; BrowserAdapter tracks redirect chain from page source-of-truth.
- Static tests enforce no LLM/model generation imports/calls in Hand+Adapters and retry-owner boundaries.

## 2) What Hand Does (and what it must not do)

Hand is ARIA’s deterministic execution boundary:
- Input: canonical `CapabilityCall` from Brain.
- Output: canonical `ExecutionResult` with normalized error categories and evidence.
- Responsibilities:
  - deterministic capability execution
  - hard safety vetoes (`block` / `require_human`)
  - runtime source-of-truth capture (current URL, redirect chain, window scope)
  - shared idempotency semantics across workers/restarts

Hand must not:
- run planning/reasoning loops
- call LLMs or model generation APIs
- silently auto-retry outside retry owner policy

## 3) Architecture (V2)

### 3.1 Module map (key files)

```text
core/hand/
  contracts.py                    -> canonical result/error normalization helpers
  executor.py                     -> orchestration (validate -> idempotency -> execute -> guards -> normalize)
  safety_matrix.py                -> side-effect/risk defaults + policy-based HITL gating
  telemetry.py                    -> security event taxonomy + correlation IDs
  observation_sanitizer.py        -> untrusted-content risk flags
  guards/
    url_canonicalizer.py          -> parse-once canonical URL normalization
    ssrf_guard.py                 -> file/local/metadata/private-range blocking
    domain_guard.py               -> runtime allowlist/policy enforcement
    desktop_guard.py              -> dangerous desktop action and scope checks

adapters/browser/adapter.py       -> source-of-truth page URL, redirect tracking, deterministic-only hand boundary
```

### 3.2 Execution pipeline

```text
CapabilityCall
  -> HandExecutor.execute
    -> idempotency reserve (shared)
    -> permission preflight
    -> safety matrix / desktop guard
    -> trust gate
    -> adapter execute (single attempt per try)
    -> runtime guards (SSRF/domain + sanitizer)
    -> evidence_pack build
    -> normalize ExecutionResult
    -> idempotency finalize
```

## 4) Threat Model Coverage

- Prompt injection from web/tool outputs: treated as untrusted + risk flags; side-effect actions gate to HITL.
- SSRF/local-resource abuse: blocked via canonicalized scheme/host/IP checks.
- Out-of-domain redirects: checked from runtime page URL (source-of-truth), not only tool payload.
- Duplicate side effects under retries/workers: shared idempotency reserve + CAS complete.
- Desktop mis-click/scope ambiguity: strict scope contract + ambiguity -> requires human.
- Dangerous desktop shortcuts: explicit dangerous hotkey policy.

## 5) Requirement Mapping (Evidence-backed)

| Requirement | Status | Code Locations | Tests | Reproduce | Evidence Snippet |
|---|---|---|---|---|---|
| Hand must not reason/plan/call LLM | PASS | `src/aria/adapters/browser/adapter.py:777`, `src/aria/adapters/browser/adapter.py:901`, `src/aria/adapters/browser/adapter.py:956`, `src/aria/adapters/browser/adapter.py:2419` | `tests/unit/core/test_hand_contract_guards.py:36`, `tests/unit/adapters/test_browser_adapter.py:306`, `tests/unit/adapters/test_browser_adapter.py:365`, `tests/unit/adapters/test_browser_adapter.py:375`, `tests/unit/adapters/test_browser_adapter.py:579` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py tests/unit/adapters/test_browser_adapter.py -q` | Static guard passed; `web_agent_capability_disabled_in_hand` asserted. |
| Safety matrix conservative defaults (`click/type/hotkey` high-risk) | PASS | `src/aria/core/hand/safety_matrix.py:34`, `src/aria/core/hand/safety_matrix.py:149`, `src/aria/core/hand/safety_matrix.py:186` | `tests/unit/core/hand/test_safety_matrix.py:6`, `tests/unit/core/hand/test_safety_matrix.py:14`, `tests/unit/core/hand/test_safety_matrix.py:31`, `tests/unit/core/test_hand_executor.py:178`, `tests/unit/core/test_hand_executor.py:223` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/test_safety_matrix.py tests/unit/core/test_hand_executor.py -q` | Injection risk -> `HAND_SIDE_EFFECT_REQUIRES_HITL`; phase-2 required for submit-like actions. |
| Hidden retries eliminated outside retry-owner modules | PASS | `src/aria/core/hand/executor.py:140`, `src/aria/core/hand/hand.py:181` | `tests/unit/core/test_hand_contract_guards.py:62`, `tests/unit/core/test_hand_contract_guards.py:29` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py -q` | Retry-loop static guard passed; compatibility `execute_with_retry` retained without retry loop. |
| Parse-once URL canonicalization | PASS | `src/aria/core/hand/guards/url_canonicalizer.py:29`, `src/aria/core/hand/guards/ssrf_guard.py:36`, `src/aria/core/hand/guards/domain_guard.py:45`, `src/aria/adapters/browser/adapter.py:2434` | `tests/unit/core/hand/guards/test_url_canonicalizer.py:16`, `tests/unit/core/hand/guards/test_ssrf_guard.py:23` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/guards/test_url_canonicalizer.py tests/unit/core/hand/guards/test_ssrf_guard.py -q` | `0x7f000001`, decimal loopback, IPv6 loopback, userinfo-trick all blocked consistently. |
| Runtime domain enforcement from source-of-truth | PASS | `src/aria/core/hand/executor.py:625`, `src/aria/adapters/browser/adapter.py:701`, `src/aria/adapters/browser/adapter.py:326` | `tests/integration/test_runtime_domain_source_of_truth.py:60`, `tests/integration/test_browser_adapter_redirect_chain.py:55`, `tests/e2e/test_hand_runtime_domain_guard.py:11` | `.\.venv\Scripts\python.exe -m pytest tests/integration/test_runtime_domain_source_of_truth.py tests/integration/test_browser_adapter_redirect_chain.py -q` and `set ARIA_RUN_E2E=1; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_hand_runtime_domain_guard.py -q -m e2e` | Out-of-domain detected even with no URL in tool payload; E2E test passed. |
| Desktop strict scoping and ambiguity -> HITL | PASS | `src/aria/core/hand/windows/uiref_resolver.py:78`, `src/aria/core/hand/windows/uiref_resolver.py:166`, `src/aria/core/hand/guards/desktop_guard.py:54` | `tests/unit/core/hand/windows/test_uiref_ambiguity.py:40`, `tests/unit/core/hand/windows/test_uiref_ambiguity.py:55`, `tests/unit/core/hand/guards/test_desktop_guard.py:8` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/windows/test_uiref_ambiguity.py tests/unit/core/hand/guards/test_desktop_guard.py -q` | Missing scope -> `requires_human`; ambiguity returns candidate evidence. |
| Telemetry taxonomy with correlation IDs | PASS | `src/aria/core/hand/telemetry.py:15`, `src/aria/core/hand/telemetry.py:30`, `src/aria/core/hand/executor.py:625` | `tests/unit/core/hand/test_telemetry.py:11`, `tests/integration/test_runtime_domain_source_of_truth.py:60` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/test_telemetry.py tests/integration/test_runtime_domain_source_of_truth.py -q` | Event code + reason_code + trace/session/step/call/attempt/idempotency verified. |
| Evidence pack for risky actions | PASS | `src/aria/core/hand/executor.py:539`, `src/aria/core/hand/executor.py:377`, `src/aria/core/hand/executor.py:414` | `tests/integration/test_hand_evidence_pack.py:55` | `.\.venv\Scripts\python.exe -m pytest tests/integration/test_hand_evidence_pack.py -q` | `evidence_pack` includes before/after URL, redirect_chain, locator, hashes, evidence_hash. |
| Two-phase commit for submit-like actions | PASS | `src/aria/core/hand/executor.py:276`, `src/aria/core/hand/executor.py:484` | `tests/unit/core/test_hand_executor.py:178` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_executor.py::test_submit_like_action_requires_phase2_approval_even_in_safe_context -q` | Missing phase-2 approval blocks execution before side effect. |
| Navigation watcher / redirect chain | PASS | `src/aria/adapters/browser/adapter.py:326`, `src/aria/adapters/browser/adapter.py:340`, `src/aria/adapters/browser/adapter.py:2563` | `tests/unit/adapters/test_browser_adapter.py:388`, `tests/integration/test_browser_adapter_redirect_chain.py:55` | `.\.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_browser_adapter.py tests/integration/test_browser_adapter_redirect_chain.py -q` | Redirect chain captured from `page` state and attached to result payload. |
| Dangerous hotkey policy | PASS | `src/aria/core/hand/guards/desktop_guard.py:31`, `src/aria/core/hand/guards/desktop_guard.py:75` | `tests/unit/core/hand/guards/test_desktop_guard.py:24` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/guards/test_desktop_guard.py -q` | `alt+f4`, `win+r`, `ctrl+shift+esc` require human/block. |
| ExecutionConfig single source-of-truth | PASS | `src/aria/core/hand/executor.py:721`, `src/aria/core/hand/executor.py:606` | `tests/unit/core/test_hand_contract_guards.py:13`, `tests/unit/core/test_hand_executor.py:142` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py tests/unit/core/test_hand_executor.py::test_executor_uses_execution_config_timeout_and_ignores_timeout_in_parameters -q` | Params timeout/retry stripped; runtime timeout comes from `ExecutionConfig`. |
| Shared idempotency across workers/restarts | PASS | `src/aria/core/hand/idempotency/store.py`, `src/aria/core/hand/idempotency_store.py`, `src/aria/adapters/redis/state_store.py:236` | `tests/unit/core/hand/idempotency/test_store_semantics.py:8`, `tests/integration/test_hand_executor_idempotency_shared.py:64` | `.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand/idempotency/test_store_semantics.py tests/integration/test_hand_executor_idempotency_shared.py -q` | Shared run shows cache-hit logs and single side-effect execution. |

## 6) Capability Safety Matrix

Source: `src/aria/core/hand/safety_matrix.py:34`

| capability_id | side_effect_level | default_requires_human | domain-affecting | blocked destinations apply | idempotency enforced | post-action verification |
|---|---:|---:|---:|---:|---:|---|
| web.navigate | write | false | Y | Y | Y | `current_url` + domain/ssrf guard |
| web.click | submit | true | Y | Y | Y | `current_url` + redirect chain + evidence pack |
| web.fill | write | true | Y | Y | Y | `current_url` + evidence pack |
| web.select | write | true | Y | Y | Y | `current_url` + evidence pack |
| web.upload | submit | true | Y | Y | Y | `current_url` + evidence pack |
| web.extract | read | false | Y | Y | Y | runtime URL capture + payload normalization |
| web.screenshot | read | false | Y | Y | Y | screenshot ref hash in evidence pack |
| web.scroll | write | false | Y | Y | Y | scroll state + runtime URL capture |
| web.wait | read | false | Y | Y | Y | runtime URL capture |
| desktop.click | submit | true | N | N | Y | scope + reliability guard + window signature |
| desktop.type | submit | true | N | N | Y | scope + reliability guard + window signature |
| desktop.hotkey | submit | true | N | N | Y | dangerous hotkey policy + scope |
| desktop.ui.click_element | submit | true | N | N | Y | scoped resolver + ambiguity handling |
| desktop.ui.type_in_element | submit | true | N | N | Y | scoped resolver + ambiguity handling |
| desktop.window.close | submit | true | N | N | Y | scope + confirmation |
| desktop.window.maximize | write | false | N | N | Y | reliability stabilization hooks |
| desktop.window.minimize | write | false | N | N | Y | reliability stabilization hooks |
| desktop.window.list | read | false | N | N | Y | deterministic snapshot |
| desktop.ui.find_element | read | false | N | N | Y | scoped search |
| desktop.ui.get_tree | read | false | N | N | Y | deterministic tree extraction |
| cursor.run_command | submit | true | N | N | Y | approval + normalized result |

## 7) Security Event Taxonomy

Source: `src/aria/core/hand/telemetry.py:15`

| Event Code | Trigger |
|---|---|
| `HAND_SSRF_BLOCKED` | runtime destination blocked by SSRF guard |
| `HAND_DOMAIN_VIOLATION` | runtime URL violates domain policy |
| `HAND_IDEMPOTENCY_HIT` | duplicate request served from idempotency record |
| `HAND_DESKTOP_AMBIGUOUS_UIREF` | resolver found multiple candidates |
| `HAND_UAC_DETECTED` | privileged/UAC dialog detected |
| `HAND_SIDE_EFFECT_REQUIRES_HITL` | side-effect action requires explicit human approval |

All BLOCK/REQUIRE_HITL events include correlation IDs: `trace_id`, `session_id`, `step_id`, `call_id`, `attempt`, and `idempotency_key` when available.

## 8) ReAct / Cloned Tool Audit

| Path | Finding | In Hand execution path? | Action taken |
|---|---|---|---|
| `src/aria/adapters/browser/adapter.py` | browser-use/llm-react scaffolding existed | Previously reachable via fallback; now blocked | `self._browser_use_enabled=False`, `execute_natural_language()` hard-disabled, `WEB_AGENT` vetoed, `_execute_with_browser_use()` returns disabled |
| `src/aria/adapters/ml/adapter.py` | deterministic helper contains token string `react` in skill list | Yes (ML adapter), but not model call | Kept deterministic; no LLM imports/calls |
| `vendor/browser-use/**` | third-party agentic package present in repo | No (not reachable from Hand runtime) | Not removed; runtime guard prevents invocation from Hand |

Static proof: `tests/unit/core/test_hand_contract_guards.py:36` fails if LLM/model-generation imports/calls appear in Hand/Adapters execution boundary.

## 9) Reproducible Verification Commands

Run from repo root:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_contract_guards.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/core/hand -q
.\.venv\Scripts\python.exe -m pytest tests/unit/adapters/test_browser_adapter.py -q
.\.venv\Scripts\python.exe -m pytest tests/unit/core/test_hand_executor.py -q
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hand_executor_idempotency_shared.py tests/integration/test_runtime_domain_source_of_truth.py tests/integration/test_hand_desktop_stabilization.py tests/integration/test_browser_adapter_redirect_chain.py tests/integration/test_hand_evidence_pack.py -q
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests/e2e/test_hand_runtime_domain_guard.py -q -m e2e
```

Observed outputs:
- Unit guards: `6 passed`
- Hand unit suite: `36 passed`
- Browser adapter unit: `33 passed`
- HandExecutor unit: `6 passed`
- Integration Hand V2 slice: `5 passed`
- E2E-ish domain guard: `1 passed`

Idempotency evidence run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_hand_executor_idempotency_shared.py -q -s
```

Log excerpt:

```text
Idempotency cache hit ... source=shared
Idempotency cache hit ... source=shared
```

## 10) Merge Gate Checklist

- [x] Hand execution path contains no LLM/model generation calls.
- [x] Agentic browser loop is disabled/vetoed at boundary.
- [x] URL canonicalization is shared and consistent in SSRF/domain checks.
- [x] Runtime domain enforcement uses source-of-truth page URL.
- [x] Shared idempotency semantics proven across worker instances.
- [x] ExecutionConfig is the only timeout/retry authority at Hand runtime.
- [x] Desktop scope/ambiguity policy enforced and tested.
- [x] Dangerous hotkey policy enforced and tested.
- [x] Security event taxonomy is standardized and validated.
- [x] Evidence pack includes deterministic forensic fields.
- [x] Unit/integration/e2e-ish slices are reproducibly green.

## 11) Known Limitations

- Vendor `browser-use` package still exists in repository for compatibility; it is disabled from Hand runtime path rather than physically removed.
- Redirect chain tracking is in-memory per adapter instance; cross-process redirect history persistence is intentionally out of scope for this pass.

