# BRAIN_REFACTOR_REPORT

## Executive Summary
This refactor hardens ARIA Brain for production correctness and determinism with a schema-first capability layer, stronger runtime safety controls, and modular executor structure.

Core outcomes:
- Brain planning/execution is now capability-spec validated before action.
- Runtime execution uses a single canonical `ExecutionConfig` and canonical `ExecutionContext` type end-to-end.
- Reasoner no longer asks for or stores chain-of-thought; it emits strict structured decisions.
- Observer/Reasoner now enforce explicit untrusted-data boundaries and prompt-injection risk signaling.
- Runtime domain policy is enforced after action/navigation outcomes, not only at planning time.
- Executor logic is split into reusable core helpers and playbooks.
- Brain-to-LLM routing supports reliability modes (`HIGH` vs `FAST`/`BALANCED`) and uses `HIGH` in safety-critical decisions.
- Minimal memory fixes were applied only where Brain correctness depended on them.

## Architecture After Refactor

### New/Updated Module Layout
- `src/aria/core/brain/capability_specs.py`
  - Capability contracts (params schema, expected outputs, side-effect class, default execution config).
- `src/aria/core/brain/executor_core.py`
  - Central validation, execution-config resolution, runtime destination/domain enforcement.
- `src/aria/core/brain/observation_sanitizer.py`
  - Trust-boundary tagging and injection/SSRF/local-resource risk detection on observations.
- `src/aria/core/brain/nodes/planner.py`
  - Validates planned steps against capability registry and normalizes execution config/params.
- `src/aria/core/brain/nodes/reasoner.py`
  - Strict non-CoT decision schema and risk-aware safe fallbacks.
- `src/aria/core/brain/nodes/executor.py`
  - Uses `ExecutorCore` for defense-in-depth validation and runtime domain checks.
- `src/aria/core/brain/playbooks/web_extraction.py`
  - Extracted deterministic playbook flow from executor monolith.
- `src/aria/core/llm/router.py`
  - Reliability mode support in routing decisions.

### Responsibility Boundaries
- Planner: build and validate plan structure only (schema-first, policy-aware defaults).
- Reasoner: choose next action class (`execute_next/replan/request_human/stop`) using concise rationale.
- Executor: execute validated steps, enforce runtime policy/trust constraints, normalize results.
- Observer: gather signals and sanitize untrusted observation payloads before Reasoner consumption.

## Threat Model and Mitigations

### Prompt Injection and Untrusted Content
- Threat: malicious page text/tool output attempts to override agent instructions.
- Mitigation:
  - Observations are marked `trust_boundary=untrusted` and risk-flagged.
  - Injection patterns trigger `prompt_injection_suspected`.
  - Planner/Reasoner instructions explicitly ignore untrusted content instructions.
  - Reasoner converts high-risk conditions to safer decisions (`request_human`/`stop`).

### SSRF / Local Resource Abuse
- Threat: navigation/access to local files, localhost, metadata endpoints.
- Mitigation:
  - URL schema validation blocks dangerous destination patterns at capability parameter validation.
  - Runtime destination guard blocks `file://`, localhost, and metadata hosts if surfaced in runtime payload.

### Out-of-Domain Navigation
- Threat: action causes navigation beyond allowed domain policy.
- Mitigation:
  - Runtime post-action domain policy check after successful web actions.
  - If violation: block or require HITL (policy-dependent) and emit security event.

### Unsafe Side Effects
- Threat: execution of write/submit capability without intended human oversight.
- Mitigation:
  - Side-effect level encoded in capability specs.
  - Planner and executor enforce default `requires_human` behavior per policy/preferences.

## Requirement Mapping (Section B)

## B1) Schema-first Brain
Status: PASS

Code locations:
- `src/aria/core/brain/capability_specs.py`
  - `CapabilitySpec`, `CapabilitySpecRegistry`, per-capability contracts.
  - `NavigateParams` validation includes local/metadata URL blocking.
- `src/aria/core/brain/nodes/planner.py`
  - step-level pre-validation via `ExecutorCore.validate_step`.
  - normalized params + default execution config injection.
- `src/aria/core/brain/nodes/executor.py`
  - defense-in-depth runtime re-validation prior to execution.
  - validation failures converted to `ExecutionResult` with `ErrorCategory.VALIDATION`.

Tests:
- `tests/unit/core/brain/test_schema_first_validation.py`
  - invalid capability id rejected.
  - invalid params rejected.
  - side-effect defaults to `requires_human` when configured.
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_validation_failure_returns_validation_error`

Manual verification:
1. Create plan step with unknown capability.
2. Run planner/executor path.
3. Confirm failure category is validation and no tool side-effect runs.

## B2) Unified ExecutionConfig and ExecutionContext
Status: PASS

Code locations:
- `src/aria/core/brain/nodes/executor.py`
  - config comes from `ExecutorCore.resolve_execution_config(...)`.
  - no timeout/retry reads from `step.parameters`.
  - always calls `CapabilityCall.ensure_idempotency_key()` before execution.
- `src/aria/core/brain/executor_core.py`
  - canonical config coercion and resolution.
- `src/aria/core/schemas/execution.py`
  - canonical `ExecutionContext` used across layers.
- `src/aria/core/hand/capability.py`
  - local duplicate `ExecutionContext` removed; imports canonical schema type.

Tests:
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_uses_execution_config_not_step_parameters`
- `tests/unit/core/test_hand_executor.py::test_capability_call_idempotency_key_stable`

Manual verification:
1. Set conflicting timeout in `step.parameters` and `step.execution_config`.
2. Execute step.
3. Confirm runtime uses only `ExecutionConfig` values.

## B3) Remove chain-of-thought from Reasoner
Status: PASS

Code locations:
- `src/aria/core/brain/nodes/reasoner.py`
  - strict JSON schema: `decision`, `rationale_short`, `risk_flags`, `confidence`, `expected_state_change`, `needs_observation`.
  - no storage of long hidden reasoning traces.
  - risk-sensitive stop path sets explicit safety failure (`reasoner_safety_stop`).

Tests:
- `tests/unit/core/brain/test_injection_safety.py`
  - reasoner chooses safer decision when injection risk exists.

Manual verification:
1. Inspect reasoner prompt and result payload in logs.
2. Confirm only short rationale bullets are persisted.
3. Confirm no step-by-step CoT text is required or stored.

## B4) Prompt injection and untrusted-data hardening
Status: PASS

Code locations:
- `src/aria/core/brain/observation_sanitizer.py`
  - injection patterns and local/metadata/SSRF indicators.
  - emits trust/risk metadata on observation.
- `src/aria/core/brain/nodes/observer.py`
  - sanitizer integrated into normal and fallback observation paths.
- `src/aria/core/brain/nodes/reasoner.py`
  - consumes risk flags and chooses safer outcomes.
- `src/aria/core/brain/capability_specs.py`
  - navigation URL-level local/metadata denylist.

Tests:
- `tests/unit/core/brain/test_injection_safety.py::test_observation_sanitizer_flags_injection`
- `tests/unit/core/brain/test_injection_safety.py::test_reasoner_requests_human_when_injection_suspected`

Manual verification:
1. Feed observation text containing "ignore previous instructions".
2. Confirm `risk_flags` contains `prompt_injection_suspected`.
3. Confirm reasoner moves to human/replan-safe path.

## B5) Runtime domain policy enforcement
Status: PASS

Code locations:
- `src/aria/core/brain/executor_core.py`
  - `enforce_runtime_destination(...)` checks runtime URL against domain policy.
- `src/aria/core/brain/nodes/executor.py`
  - executes runtime guard post-success and blocks/HITL based on policy.

Tests:
- `tests/unit/core/brain/test_executor_hardening.py::test_executor_runtime_guard_blocks_local_resource`

Manual verification:
1. Simulate capability success returning `url=file:///...` or out-of-domain URL.
2. Confirm executor blocks or requests HITL based on mode/policy.
3. Confirm security event emitted with runtime violation code.

## B6) Executor modularization
Status: PASS

Code locations:
- Added `src/aria/core/brain/executor_core.py` (shared deterministic execution helpers).
- Added `src/aria/core/brain/playbooks/web_extraction.py` (moved extraction playbook out of executor node).
- Updated `src/aria/core/brain/nodes/executor.py` to orchestrate via core/playbook modules.

Tests:
- `tests/integration/test_brain_hardening_mini_loop.py`
- `tests/integration/test_brain_graph.py`

Manual verification:
1. Run integration mini loop.
2. Confirm behavior unchanged (graph completes expected path) with modular internals.

## B7) Reliability modes for model selection
Status: PASS

Code locations:
- `src/aria/core/llm/router.py`
  - `ReliabilityMode` and routing support.
- `src/aria/core/llm/response_cache.py`
  - cache key includes reliability mode.
- `src/aria/core/llm/__init__.py`
  - exported `ReliabilityMode`.
- `src/aria/core/brain/nodes/planner.py`
  - planner calls route/generate with `reliability_mode=HIGH`.
- `src/aria/core/brain/nodes/reasoner.py`
  - reasoner calls route/generate with `reliability_mode=HIGH`.

Tests:
- Covered indirectly via planner/reasoner tests and integration loop execution.

Manual verification:
1. Enable debug logs.
2. Run planner/reasoner calls.
3. Confirm routing logs show `reliability_mode=high`.

## B8) Minimal memory fixes for Brain correctness
Status: PASS

Code locations:
- `src/aria/core/memory/episodic.py`
  - payload now serialized as JSON string (`json.dumps`) instead of `str(dict)`.
- `src/aria/core/memory/consolidation.py`
  - corrected consolidation worker call to match `MemoryManager.save_experience` signature.

Tests:
- `tests/unit/test_episodic_memory.py::test_store_experience_payload_is_json`

Manual verification:
1. Store episodic entry.
2. Read saved payload.
3. Confirm JSON parse success and normalization path remains stable.

## Additional Hardening (Requested Adjacent Modules)
Changes outside `core/brain` were minimal and required for correctness consistency:
- `src/aria/core/schemas/execution.py`: canonical execution contracts used by both brain and hand.
- `src/aria/core/hand/capability.py`: removed duplicate context model to prevent drift.
- `src/aria/core/llm/*`: reliability mode plumbing needed for safety-critical routing.
- `src/aria/core/memory/*`: minimal correctness fixes directly affecting Brain learning paths.
- `src/aria/utils/logging.py`: `typing.Self` compatibility fallback to avoid runtime breakage on older Python.

## Behavior Changes and Migration Notes
1. Runtime output contracts are stricter
- Capabilities with `expected_output_keys` now fail runtime when outputs miss required keys.
- Test/mocks must return required keys (for `web.navigate`, include `url`).

2. HITL response correlation is stricter
- `submit_hitl_response` now rejects mismatched `request_id`.

3. Side-effect policy defaults now materialized in plan steps
- Steps may now come pre-marked `requires_human=True` where spec/policy requires it.

4. Reasoner terminal safety behavior is explicit
- `stop` with risk flags yields terminal safety failure (not silent success).

## Test Inventory and Results

Executed set (targeted Brain hardening suite):
- Result: `26 passed, 5 skipped`

### Test files and coverage
- `tests/unit/core/brain/test_schema_first_validation.py`
  - plan capability id and params validation; side-effect human-default behavior.
- `tests/unit/core/brain/test_executor_hardening.py`
  - execution config source of truth; validation failure shaping; runtime local-resource/domain guard.
- `tests/unit/core/brain/test_injection_safety.py`
  - observation injection detection and safer reasoner decision.
- `tests/integration/test_brain_hardening_mini_loop.py`
  - mini end-to-end Brain loop using mocked Hand/LLM.
- `tests/integration/test_brain_graph.py`
  - graph-level integration run with hardened brain pipeline.
- `tests/unit/test_hitl_node.py`
  - HITL flow and request-id correlation mismatch rejection.
- `tests/e2e/test_hitl_e2e.py`
  - HITL E2E scenarios (skipped in current environment).
- `tests/unit/core/test_hand_executor.py`
  - idempotency key stability and hand execution contract behavior.
- `tests/unit/test_episodic_memory.py`
  - JSON-safe episodic payload persistence.
- `tests/unit/test_planner.py`
  - planner stability/regression checks after schema-first changes.

## Known Limitations
- Output validation uses `expected_output_keys` and optional output model hooks; not all capabilities currently define full output models.
- Runtime domain enforcement depends on runtime payload exposing URL (`url/page_url/current_url`).
- SSRF guard is hostname/scheme based; DNS rebinding-level defenses should also be enforced at lower network boundary.
- Some E2E tests are environment-dependent and were skipped.

## Next Recommended Steps
1. Expand capability output contracts with explicit `OutputModel` for high-risk capabilities.
2. Add deep SSRF protections in transport/runtime adapters (network-level deny rules).
3. Add a dedicated integration test suite for runtime out-of-domain redirects with real browser traces.

## Final Requirement Checklist
- B1 Schema-first Brain: PASS
- B2 Unified ExecutionConfig/ExecutionContext: PASS
- B3 Remove CoT from Reasoner: PASS
- B4 Prompt injection/untrusted hardening: PASS
- B5 Runtime domain enforcement: PASS
- B6 Executor modularization: PASS
- B7 Reliability modes: PASS
- B8 Minimal memory fixes: PASS

Overall verdict: PASS
