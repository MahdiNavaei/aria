# ARIA User-Presentable Demo Verification

**Checkpoint target:** `[60] User-Presentable Demo Verified`  
**Verification date:** 2026-06-04  
**Workspace:** `D:\Projects\ARIA`  
**Baseline:** [ARIA_CURRENT_REALITY_BASELINE.md](ARIA_CURRENT_REALITY_BASELINE.md), checkpoint `[59]` in [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)

## 1. Executive Verdict

### Public/User-Presentable Verdict: **NO-GO**

The current repository does **not** yet support an honest public user-presentable demo of a live Job Apply workflow.

The strongest verified result is a **controlled internal scripted mini-demo** using the real API task contract, shared task runtime, LangGraph Brain graph, PlannerNode, ReasonerNode, ExecutorNode, real HandExecutor safety/evidence wrappers, HITL node/API contract, and durable evidence-bundle writer, while replacing external LLM, Eye/browser, Hand/browser adapter, Redis, and MCP dependencies with deterministic fakes or in-memory stores.

### Controlled Internal Demo Verdict: **GO, with constraints**

The controlled mini-demo completed:

- `POST /api/tasks/` returned HTTP `200` and a created `job_apply` task.
- Shared `aria.api.task_runtime.run_task_execution(...)` returned `completed`.
- Brain graph completed a one-step `web.navigate` plan in 5 graph updates.
- PlannerNode, Eye observation, ReasonerNode, ExecutorNode, HandExecutor, Policy Wall, sandbox checks, and evidence generation were exercised.
- Hand produced a successful evidence pack with an evidence hash and a durable evidence bundle.
- HITL approve handling was exercised separately through both `HITLNode` and `POST /api/tasks/{task_id}/hitl`.
- Memory/learning write was exercised through `agent_learning_events.jsonl`.

This is not equivalent to a live user demo because:

- Default `.venv` import still fails without `PYTHONPATH=D:\Projects\ARIA\src`.
- Docker was unavailable; Docker-gated E2E tests remained skipped even with `ARIA_RUN_E2E=1`.
- Redis was unavailable, Qdrant returned `503`, and the full `Brain.run(...)` strict infrastructure preflight was not proven.
- No live frontend browser session, real website, real Eye screenshot, real Hand browser adapter, real MCP server, or real external LLM was used.
- The clean run unexpectedly emitted an unauthenticated Hugging Face Hub warning from a runtime memory/learning/vector path.
- Historical `D:\Projects\WorkFinder` path drift remains.

## 2. Selected Mini-Demo

### Workflow

> Open the safe job posting at `https://www.linkedin.com/jobs/view/123` and verify the page is reachable.

### Safety Boundaries

- No real website was visited.
- No form was submitted.
- No job application was sent.
- No desktop interaction was performed.
- External LLM, Eye/browser, and Hand/browser adapter calls were replaced with deterministic fakes.
- Redis-backed state was replaced with in-memory state for the harness.
- MCP bootstrap explicitly reported `required=false`.
- The real HandExecutor still applied policy, sandbox, idempotency, evidence-pack, and producer-instrumentation logic.

### Runtime Flow Actually Exercised

```text
User-like request
  -> FastAPI POST /api/tasks/ (auto_execute=false)
  -> shared task_runtime.run_task_execution
  -> deterministic GraphBrainHarness
  -> LangGraph Brain
  -> PlannerNode (fake LLM/router)
  -> ObserverNode -> fake Eye.observe
  -> ReasonerNode (fake structured decision)
  -> ExecutorNode
  -> real HandExecutor
  -> Policy Wall / sandbox / idempotency / evidence
  -> fake external Hand adapter
  -> durable evidence bundle + learning event

Separate approval proof:
  -> HITLNode with in-memory response
  -> POST /api/tasks/demo-hitl-session/hitl
```

The FastAPI request used `auto_execute=false`; the shared task runtime was invoked separately. Therefore, a single live HTTP background task from API creation through terminal completion was **not** proven.

## 3. Active Capabilities in Demo

| Capability | Runtime Status | Advisory / Disabled | Evidence / Artifacts | Notes |
|---|---|---|---|---|
| API task creation | **Active** | Frontend browser not run | HTTP `200`; created task with `domain=job_apply`, `status=created`, phase9 journey/cohort fields | Used FastAPI `TestClient`; `auto_execute=false` |
| Shared API task runtime | **Active** | External dependencies replaced | Outcome `status=completed`, `forced_terminal=false`, no error/error code | Proves normalized terminal-status contract |
| Brain / LangGraph | **Active in harness** | Full `Brain.run` preflight bypassed | 5 graph updates; terminal `completed`; plan complete | Direct graph harness used because Docker/Redis were unavailable |
| PlannerNode | **Active** | LLM/router fake; advanced layers partly advisory | Created one validated `web.navigate` step | Clean run patched cross-session lesson retrieval to zero |
| ReasonerNode | **Active** | LLM/router fake | Structured `execute_next` decision; `brain.step.started` events | Did not rely on reasoner exception fallback in clean run |
| Eye / ObserverNode | **Active with fake Eye** | Real VLM/browser screenshot disabled | Captured `eye.perception.completed`; synthetic page URL/title/link | Final state cleared current observation after completion; evidence remains in execution artifacts |
| ExecutorNode | **Active** | Some learning/cognitive outputs advisory | One execution-history record; plan completed | ETAC/FinalDecider selected `web.navigate` |
| HandExecutor | **Active** | External Hand adapter fake; trust scoring skipped for local adapter | Successful `web.navigate`; evidence pack; evidence bundle | Policy, sandbox, idempotency, evidence, and producer instrumentation executed |
| Policy Wall / Action Firewall | **Active** | No denied action in mini-demo | Evidence pack: `decision=allow`, `reason_code=allow_default` | Unsafe Eye-to-Hand integration test also passed separately |
| Sandbox | **Active** | Container was not actually used for this safe navigation | Evidence pack: `sandbox_allow`, `sandbox_required=false` | Safe-read navigation path |
| HITL node | **Active separately** | Not triggered by the safe navigation step | HITL approve moved state to `executing`, request cleared | In-memory auto-response |
| HITL API | **Active separately** | Route submit function deterministic in harness | HTTP `200`, `status=accepted`, `action=approve` | Route contract and targeted tests passed |
| Evidence pack | **Active** | Screenshot reference synthetic | `evidence_hash=399825be2e5cc323093214d73285f692cc4a4b45b65d68d49d30ca8f77b184da` | Before/after URL, redirect chain, policy, sandbox, trust metadata present |
| Evidence bundle | **Active** | Redaction status `not_applied` | Durable bundle `evb_023d55639787697d`, quality `0.95` | Three primary artifacts hashed in manifest |
| Memory read | **Disabled in clean harness** | Cross-session retrieval patched to empty | Clean run reported zero retrieved lessons | Earlier first harness run retrieved six lessons and was noisy |
| Learning write | **Active** | Learning effects mostly advisory | `agent_learning_events.jsonl`, 2 records total across both harness attempts | Includes action correlation and advanced cognitive summaries |
| Cognitive/learning layers | **Active metadata; mixed enforcement** | State sufficiency, observation fabric, world model, recovery, skill influence include advisory behavior | Present in `last_result` and learning event | State sufficiency verdict was insufficient but action remained annotate-only/advisory |
| Teacher/Judge | **Advisory / not triggered** | No teacher request/judge verdict | `teacher_trigger_summary.should_trigger=false` | No failure/low-confidence trigger |
| MCP bootstrap | **Disabled / not required** | No live MCP server used | Harness bootstrap diagnostics: `not_required_for_job_apply_demo` | Executor metadata nevertheless recorded an MCP selection outcome; needs review |
| QLoRA | **Not used** | Experimental/not proven in runtime | Targeted QLoRA pipeline/metrics tests passed | No adapter train/load/inference/promotion proof |
| UI | **Not run as browser UI** | UI helper/component and API tests only | HITL panel tests and API smoke passed | No Playwright/live frontend proof |

## 4. Key Runtime Evidence

### Mini-Demo Summary

| Field | Result |
|---|---|
| API create status | `200` |
| API-created task status | `created` |
| API-created domain | `job_apply` |
| Shared task runtime status | `completed` |
| Forced terminal normalization | `false` |
| Brain graph status | `completed` |
| Brain graph updates | `5` |
| Execution-history records | `1` |
| Plan complete | `true` |
| Executed capability | `web.navigate` |
| Fake external Hand calls | `1` |
| Evidence pack present | `true` |
| Evidence hash present | `true` |
| Durable evidence bundle present | `true` |
| HITL node after approval | `executing` |
| HITL API response | `accepted` |
| MCP required | `false` |

### Captured Event Types

The clean harness captured 10 events:

1. `brain.plan.created`
2. `eye.perception.completed`
3. `brain.step.started`
4. `brain.step.started`
5. `agent.command`
6. `hand.execution.started`
7. `hand.execution.completed`
8. `brain.step.completed`
9. `human.action.received`
10. `human.feedback.received`

### Durable Artifacts

| Artifact | Purpose / Metadata | Verification |
|---|---|---|
| [reports/user_demo_verified/mini_demo_20260604/agent_learning_events.jsonl](reports/user_demo_verified/mini_demo_20260604/agent_learning_events.jsonl) | Action-correlation and cognitive/learning summaries; 2 records; 100,604 bytes | Exists and read |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/manifest.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/manifest.json) | Evidence bundle manifest; `web.navigate`; quality `0.95`; redaction `not_applied` | Exists and read |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/evidence_pack.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/evidence_pack.json) | Before/after URL, redirect chain, synthetic screenshot hash, policy/sandbox/trust metadata | Exists and read |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/observation_summary.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/observation_summary.json) | Producer observation summary | Exists; hash listed in manifest |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/result_payload_compact.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/result_payload_compact.json) | Compact Hand execution payload | Exists; hash listed in manifest |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/hashes.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/hashes.json) | Artifact SHA-256 map | Exists and read |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/redaction_report.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/redaction_report.json) | Minimal redaction report | Exists; status `not_applied` |
| [data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/summary.json](data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/summary.json) | Evidence summary; success, runtime URL, result keys | Exists and read |

The first harness attempt also produced `data/artifacts/evidence/2026-06-04/demo-user-path-20260604/step_1/evb_ad9c1cec94877758/`. It used an incorrectly patched synchronous fake Eye, so it is retained as evidence of the failed/partial attempt but is not the primary verification artifact.

## 5. Test and Verification Results

### Import and Path Checks

| Check | Result |
|---|---|
| Global `python --version` | `Python 3.10.11` |
| `.venv` Python version | `Python 3.13.10` |
| `.venv` default `import aria` | **Failed:** `ModuleNotFoundError: No module named 'aria'` |
| `.venv` import with `PYTHONPATH=D:\Projects\ARIA\src` | **Passed:** resolved to `D:\Projects\ARIA\src\aria\__init__.py` |
| WorkFinder path drift | **Confirmed** in baseline/ledger, QLoRA run metadata, phase evidence, generated reports/scripts, and selected tests |

The narrowed non-report scan returned WorkFinder references in:

- [data/qlora/runs.json](data/qlora/runs.json): 12 matches
- [evidence/phase9/perf_gate_result.json](evidence/phase9/perf_gate_result.json): 2 matches
- [evidence/phase10/phase10_gate_result.json](evidence/phase10/phase10_gate_result.json): 6 matches
- [outputs/master_pipeline_evidence/qlora_training_catalog.json](outputs/master_pipeline_evidence/qlora_training_catalog.json): 7 matches
- [outputs/master_pipeline_evidence/phase7_replay_diff.json](outputs/master_pipeline_evidence/phase7_replay_diff.json): 1 match
- [outputs/master_pipeline_evidence/phase6_disaster_drill.json](outputs/master_pipeline_evidence/phase6_disaster_drill.json): 1 match
- [outputs/master_pipeline_evidence/phase6_1_soak_canary_report.json](outputs/master_pipeline_evidence/phase6_1_soak_canary_report.json): 1 match
- [scripts/generate_aria_codebase_report.py](scripts/generate_aria_codebase_report.py): 1 match
- [src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md](src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md): 2 matches
- Selected policy/replay tests and report-label code also retain WorkFinder naming.

### Syntax Verification

`py_compile` passed for 23 selected modules covering API, task runtime, Brain graph/nodes, Hand, Eye, Policy Wall, MCP, HITL, and UI helpers.

### Targeted Pytest Slices

| Slice | Result | Notes |
|---|---:|---|
| Brain resilience/hardening + nominal full workflow | `42 passed, 1 skipped` | Full-workflow E2E skipped by E2E gate |
| Full-workflow E2E with skip reason | `1 skipped` | Initially: set `ARIA_RUN_E2E=1` |
| Hand + evidence + domain-guard E2E | `10 passed, 1 skipped` | Real Hand domain-guard E2E gated |
| HITL node/timeout/API/UI + HITL E2E | `23 passed, 5 skipped` | Five HITL E2E tests gated |
| Policy Wall / Action Firewall / defaults / safety gate | `21 passed` | No skips/failures |
| API/UI smoke, task runtime, REST/WS parity, job endpoint | `34 passed, 1 warning` | Qdrant version-check warning |
| Evidence bundle + Hand evidence | `3 passed` | Durable evidence behavior covered |
| MCP bootstrap/selector/WS gating | `8 passed` | No live MCP server |
| QLoRA pipeline + metrics state | `15 passed` | No live training or runtime adapter |
| Eye-to-Hand firewall safe path | `1 passed` | Unsafe command blocked before Hand adapter call |
| Full workflow + HITL E2E with `ARIA_RUN_E2E=1` | `6 skipped` | Docker unavailable |

No targeted pytest slice failed.

## 6. Failures / Skipped Steps

### Failed or Unavailable

1. **Default import failed**
   - `.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"`
   - Failure: `ModuleNotFoundError: No module named 'aria'`.

2. **Docker unavailable**
   - `tests/e2e/test_full_workflow.py` and five `tests/e2e/test_hitl_e2e.py` tests remained skipped with `ARIA_RUN_E2E=1`.
   - Exact skip reason: `Docker not available`.

3. **Redis unavailable**
   - Mini-demo logs reported connection refusal to `localhost:6379`.
   - The harness used in-memory state.

4. **Qdrant unavailable/degraded**
   - API test emitted a Qdrant compatibility/version warning.
   - Mini-demo policy lookup logged an unexpected `503 Service Unavailable`.

5. **Unexpected external model/network behavior**
   - Mini-demo emitted: unauthenticated Hugging Face Hub request warning.
   - A sentence-transformers/memory path loaded model weights despite fake external task adapters.
   - This is unsuitable for a deterministic offline demo until guarded.

6. **Live UI/browser path not run**
   - No Playwright frontend run.
   - No real browser page or real screenshot.
   - No real user click through the frontend.

7. **Live Job Apply action not run**
   - The demo stopped at safe synthetic navigation.
   - No form fill, login, upload, click-to-submit, or application submission.

8. **Full API background execution not proven**
   - API creation used `auto_execute=false`.
   - Shared task runtime was invoked separately.

9. **MCP not proven**
   - Task bootstrap declared MCP not required.
   - No live MCP tool call occurred.
   - Executor metadata selected `time` for the successful navigation outcome, which is suspicious and should be reviewed.

10. **QLoRA not used**
    - Unit pipeline/metrics tests passed only.
    - No training, adapter loading, inference routing, promotion, or rollback proof.

11. **Memory read intentionally skipped in clean harness**
    - Cross-session retrieval was patched to empty to avoid external/vector dependencies.
    - Learning write and evidence generation were active.

### Advisory / Partial Implementations Observed

- State sufficiency was enabled in advisory mode and reported `INSUFFICIENT`, but selected `annotate_only`.
- Observation fabric was enabled in advisory mode and reported an unstable repeated-capture comparison.
- Multi-view world model and simulation-divergence recovery produced advisory summaries.
- Skill retrieval/reuse metadata was produced, but synthesis was not applied.
- Teacher/Judge trigger evaluated to false; no teacher or judge execution occurred.
- Trust scoring was skipped for the local fake adapter.
- Evidence redaction report status was `not_applied`.

## 7. Next Steps

### Required Before a Public/User Demo

1. Fix or formally package the repository so `.venv` imports `aria` without manual `PYTHONPATH`.
2. Remove or regenerate WorkFinder-path evidence from `D:\Projects\ARIA`.
3. Start and verify Docker, Redis, Kafka, and Qdrant; rerun Docker-gated E2E tests with `ARIA_RUN_E2E=1`.
4. Add a committed, deterministic demo harness that drives a single HTTP `auto_execute=true` request through terminal state.
5. Run a real frontend Playwright journey against the live backend and capture screenshots/WebSocket events.
6. Use a local deterministic fake web server or allowlisted test page to prove real Eye/browser and Hand/browser adapters without touching a production site.
7. Prove a real HITL interruption initiated by the workflow, followed by an API/UI approval that resumes the same task.
8. Disable or explicitly gate Hugging Face/mem0/Qdrant network/model initialization for offline/demo mode.
9. Review MCP selection so a job-apply `web.navigate` result cannot misleadingly report the `time` server.
10. Verify evidence redaction or explicitly document why `not_applied` is acceptable for synthetic demo artifacts.

### Follow-Up / Experimental

- Keep QLoRA disabled or explicitly experimental until train, eval, load, canary, promotion, and rollback are proven.
- Rerun live memory read/write only after Redis/Qdrant are healthy and outbound model/network behavior is controlled.
- Clean or isolate the very dirty worktree before creating release evidence.

## 8. Evidence Pack

### 8.1 Summary of Intent

Verify one safe, observable, minimal Job Apply mini-demo path from current checkpoint `[59]`, classify active/advisory/disabled capabilities, and decide whether it is user-presentable.

### 8.2 Changed Files

- Added: `ARIA_USER_DEMO_VERIFIED.md`
- Modified: `Docs/AGENTS_LEDGER.md` with checkpoint `[60]`
- Runtime-generated evidence:
  - `reports/user_demo_verified/mini_demo_20260604/agent_learning_events.jsonl`
  - `data/artifacts/evidence/2026-06-04/demo-user-path-20260604/step_1/evb_ad9c1cec94877758/*`
  - `data/artifacts/evidence/2026-06-04/demo-user-path-20260604-clean/step_1/evb_023d55639787697d/*`

No product code was modified by this verification. Existing modifications to `src/aria/core/brain/nodes/planner.py` and `src/aria/core/brain/nodes/executor.py` predated this task and were not reverted or changed.

### 8.3 Commands Run

All commands were run from `D:\Projects\ARIA`.

```powershell
git status --short --branch
git log -1 --oneline
python --version
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
$env:PYTHONPATH='D:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
```

```powershell
rg --count-matches "WorkFinder|D:\\Projects\\WorkFinder|D:/Projects/WorkFinder" ARIA_CURRENT_REALITY_BASELINE.md Docs/AGENTS_LEDGER.md data/qlora evidence/phase9 evidence/phase10 outputs/master_pipeline_evidence config scripts src/aria tests --glob '!**/.pytest-tmp/**' --glob '!**/node_modules/**'
```

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src'
$files = @(
  'src\aria\api\main.py',
  'src\aria\api\task_runtime.py',
  'src\aria\api\routes\tasks.py',
  'src\aria\api\routes\hitl.py',
  'src\aria\api\routes\jobs.py',
  'src\aria\api\websocket\server.py',
  'src\aria\core\brain\graph.py',
  'src\aria\core\brain\state.py',
  'src\aria\core\brain\nodes\planner.py',
  'src\aria\core\brain\nodes\executor.py',
  'src\aria\core\brain\nodes\observer.py',
  'src\aria\core\brain\nodes\hitl.py',
  'src\aria\core\hand\executor.py',
  'src\aria\core\hand\hand.py',
  'src\aria\core\hand\evidence_pack.py',
  'src\aria\core\eye\eye.py',
  'src\aria\core\policy_wall\engine.py',
  'src\aria\core\policy_wall\action_firewall.py',
  'src\aria\core\mcp\task_bootstrap.py',
  'src\aria\core\mcp\selector.py',
  'src\aria\hitl\timeout_worker.py',
  'src\aria\ui\components\hitl_panel.py',
  'src\aria\ui\services\api_client.py'
)
.\.venv\Scripts\python.exe -m py_compile @files
```

Targeted pytest commands:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src'
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_graph_resilience.py tests\unit\core\brain\test_observe_before_act.py tests\unit\core\brain\test_executor_hardening.py tests\e2e\test_full_workflow.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\core\test_hand_executor.py tests\integration\test_hand_evidence_pack.py tests\unit\core\hand\test_evidence_pack_phase5.py tests\e2e\test_hand_runtime_domain_guard.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\test_hitl_node.py tests\unit\hitl\test_timeout_worker.py tests\integration\test_tasks_hitl_route.py tests\e2e\test_hitl_e2e.py tests\unit\ui\test_hitl_panel.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\core\policy_wall\test_policy_engine.py tests\unit\core\policy_wall\test_action_firewall.py tests\unit\config\test_policy_wall_defaults.py tests\unit\test_safety_gate.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\integration\test_api.py tests\unit\api\test_task_runtime.py tests\integration\test_task_entrypoint_parity.py tests\unit\api\test_websocket_correlation_parity.py tests\integration\test_job_apply_workflow.py tests\unit\ui\test_hitl_panel.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\core\artifacts\test_evidence_bundle.py tests\integration\test_hand_evidence_pack.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\mcp\test_task_bootstrap.py tests\unit\mcp\test_selector.py tests\integration\test_mcp_ws_gating.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\unit\core\test_qlora_pipeline.py tests\unit\api\test_metrics_qlora_state.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest tests\integration\test_phase4_eye_to_hand_firewall_safe_path.py -q --tb=short
```

Docker-gated E2E command:

```powershell
$env:PYTHONPATH='D:\Projects\ARIA\src'
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests\e2e\test_full_workflow.py tests\e2e\test_hitl_e2e.py -q -rs --tb=short
```

The mini-demo was executed twice as an inline PowerShell here-string piped to `.\.venv\Scripts\python.exe -`. The clean run set `PYTHONPATH=D:\Projects\ARIA\src`, used deterministic fake LLM/Eye/external-Hand adapters plus in-memory state, invoked FastAPI `TestClient`, `run_task_execution`, the LangGraph Brain graph, real HandExecutor, HITLNode, and the HITL API route, then printed a JSON summary. The inline harness source was not persisted as a repository script.

### 8.4 Tests Run and Results

- `py_compile`: passed.
- Targeted pytest: all executed tests passed; no failures.
- Aggregate across all pytest invocations in this verification, counting intentionally repeated skip-diagnostic runs: `157 passed`, `26 skipped`, `1 warning`.
- Docker-gated E2E: `6 skipped`; Docker unavailable.
- Mini-demo clean harness: completed with API/task runtime/Brain/Hand/evidence/HITL success; emitted infrastructure/network warnings.

### 8.5 Contract / Schema Verification

- API task creation and HITL route response contracts exercised through FastAPI `TestClient`.
- Shared REST/WS task-runtime parity tests passed.
- Planner capability schema validated `web.navigate`.
- Hand `CapabilityCall` / `ExecutionResult` contract exercised through real HandExecutor.
- Evidence manifest, hashes, summary, evidence pack, and redaction report were read and cross-referenced.
- No full OpenAPI compatibility diff or full repository typecheck was run.

### 8.6 Risk and Rollback

Top risks:

- Public-demo claim would overstate the evidence because external adapters and infrastructure were fake/unavailable.
- Unexpected Hugging Face/memory network/model initialization breaks strict offline determinism.
- Historical WorkFinder paths can make evidence irreproducible.
- Dirty worktree makes attribution and release packaging risky.
- Evidence redaction was not applied.

Rollback:

- Revert/remove `ARIA_USER_DEMO_VERIFIED.md`.
- Revert only the appended checkpoint `[60]` in `Docs/AGENTS_LEDGER.md`.
- Remove the two mini-demo evidence-bundle directories and `reports/user_demo_verified/mini_demo_20260604/` if runtime artifacts are not desired.
- No product-code rollback is required because this verification did not modify product code.

### 8.7 Resume / Checkpoint Update

Checkpoint `[60] User-Presentable Demo Verified` is appended to [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md).
