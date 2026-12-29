# ARIA Controlled Live Demo Stabilization

- **Baseline:** checkpoint `[61] Public Demo Blocker Burn-down`
- **Audit date:** 2026-06-04, Asia/Tehran (`+03:30`)
- **Authoritative post-hardening run:** `iws043kl`
- **Supported workflow:** exact `example.com` page-title workflow only
- **Headline verdict:** `GO_FOR_CONTROLLED_LIVE_DEMO`
- **Public/broad ARIA readiness:** not established
- **Next recommended step:** proceed to `Demo Script and Presentation Pack`

## 1. Executive Verdict

### Verdict: `GO_FOR_CONTROLLED_LIVE_DEMO`

ARIA can now support one engineering-controlled live demonstration using the exact
goal below, explicit `Generic` domain selection, real BrowserAdapter/Hand
execution, manual HITL approval, durable terminal result state, and verified
evidence:

```text
Navigate to https://example.com and report the page title. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

The authoritative run was executed after all scoped fixes and produced:

```text
Title: Example Domain
URL: https://example.com/
Status: completed
Evidence: data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json
```

This verdict is intentionally narrow. It does not establish readiness for job
applications, arbitrary websites, form submission, irreversible actions,
desktop automation, general-purpose autonomous planning, public beta, or the
full ARIA vision.

### Exit-Criteria Result

| Criterion | Result | Evidence |
|---|---|---|
| Real browser workflow ran after all fixes | **Pass** | Run `iws043kl`; [backend_postscope.stdout.log](reports/controlled_live_demo_stabilization_20260604/backend_postscope.stdout.log) |
| Domain did not drift to `job_apply` | **Pass** | UI activity recorded `domain: generic`; Brain/Planner/Observer logged `domain=generic` |
| Final title/result visible to user | **Pass** | [Task View screenshot](output/playwright/controlled_live_demo_20260604/final-postscope-task-view.png), [Dashboard screenshot](output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.png) |
| Completion requires final result | **Pass** | Controlled completion contract requires title, exact safe URL, and verified evidence |
| HITL manual and fail-closed | **Pass** | Manual UI click caused `POST /api/tasks/iws043kl/hitl`; pending count ended at `0`; timeout tests pass |
| ETAC/safety does not silently default-pass | **Pass** | Routing safety exceptions now return `SAFETY_UNAVAILABLE`; final log contains no default-pass signature |
| No Qdrant dimension mismatch in demo-critical log | **Pass** | Semantic memory/policy retrieval explicitly skipped for the exact controlled contract; final log has zero mismatch matches |
| Stop behavior deterministic or honestly bounded | **Pass with limitation** | Stop is checked before and after Brain and suppresses later completion; cannot preempt an adapter already mid-call |
| Evidence bundle validates | **Pass** | Final bundle verified: `ok=True`, `checked_count=3`, no missing files or hash mismatches |

## 2. Fix Summary

| Issue | Root cause | Files changed | Tests added/updated | Current status |
|---|---|---|---|---|
| Domain drift | Frontend treated explicit `Generic` like `Auto`, delegating it back to backend routing | [agent-store.ts](frontend/src/stores/agent-store.ts), [test_tasks_domain_resolution.py](tests/integration/test_tasks_domain_resolution.py), [hitl-safety-contract.test.mjs](frontend/tests/hitl-safety-contract.test.mjs) | Explicit Generic preservation and backend result/domain integration coverage | **Done for controlled demo** |
| Unstable generic planning | General planner/reasoner paths could replan, use semantic retrieval, or choose unrelated actions | [controlled_demo.py](src/aria/core/brain/controlled_demo.py), [planner.py](src/aria/core/brain/nodes/planner.py), [reasoner.py](src/aria/core/brain/nodes/reasoner.py) | Narrow-goal, deterministic-plan, deterministic-reasoner tests | **Done for exact goal only** |
| Completion could be heuristic | Generic Brain completion did not require the requested title/evidence | [controlled_demo.py](src/aria/core/brain/controlled_demo.py), [graph.py](src/aria/core/brain/graph.py) | Valid completion and fail-closed missing-result tests | **Done for controlled demo** |
| Result not durable/visible | Terminal API/WS state did not retain bounded result fields; UI collapsed line breaks | [task_runtime.py](src/aria/api/task_runtime.py), [tasks.py](src/aria/api/routes/tasks.py), [server.py](src/aria/api/websocket/server.py), [task-control-panel.tsx](frontend/src/components/organisms/task-control-panel.tsx) | API runtime, REST integration, WS persistence, frontend line-break contract | **Done** |
| ETAC safety exception default-passed | Routing constraint caught safety exceptions and returned pass | [safety_gate.py](src/aria/core/safety/safety_gate.py), [constraints.py](src/aria/routing/constraints.py), [test_etac.py](tests/unit/core/test_etac.py) | Unavailable safety gate fails closed | **Done** |
| Misleading approval log | Downstream gate logged `Auto-confirming` after an already-consumed manual HITL approval | [safety_gate.py](src/aria/core/safety/safety_gate.py) | Existing safety/HITL slices rerun | **Done; behavior preserved, observability corrected** |
| Qdrant mismatch on critical path | Advisory semantic retrieval initialized a collection/config with incompatible dimensions | [planner.py](src/aria/core/brain/nodes/planner.py), [executor.py](src/aria/core/brain/nodes/executor.py), [controlled_demo.py](src/aria/core/brain/controlled_demo.py) | Controlled planner/executor tests prove retrieval/evaluator initialization is skipped | **Contained for exact demo; global mismatch unresolved** |
| Accepted stop could later complete | Runtime did not check the persisted stop flag around Brain execution | [task_runtime.py](src/aria/api/task_runtime.py), [server.py](src/aria/api/websocket/server.py) | Stop-before-Brain and WS start-control coverage | **Done with bounded limitation** |
| Eye null coordinate traceback | VLM element locations could contain `null`/invalid coordinate values | [eye.py](src/aria/core/eye/eye.py), [test_eye.py](tests/unit/core/eye/test_eye.py) | Null/invalid extraction and locate-element tests | **Done** |
| Controlled scope was initially too broad | Matcher accepted any `example.com` goal containing `page title` | [controlled_demo.py](src/aria/core/brain/controlled_demo.py), [test_controlled_demo.py](tests/unit/core/brain/test_controlled_demo.py) | Appended-action and non-root URL rejection coverage | **Done** |

### Scoped File Inventory

Added:

- [src/aria/core/brain/controlled_demo.py](src/aria/core/brain/controlled_demo.py)
- [tests/unit/core/brain/test_controlled_demo.py](tests/unit/core/brain/test_controlled_demo.py)
- [tests/unit/core/eye/test_eye.py](tests/unit/core/eye/test_eye.py)
- [ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md](ARIA_CONTROLLED_LIVE_DEMO_STABILIZATION.md)

Modified for this checkpoint:

- [src/aria/core/brain/nodes/planner.py](src/aria/core/brain/nodes/planner.py)
- [src/aria/core/brain/nodes/reasoner.py](src/aria/core/brain/nodes/reasoner.py)
- [src/aria/core/brain/nodes/executor.py](src/aria/core/brain/nodes/executor.py)
- [src/aria/core/brain/graph.py](src/aria/core/brain/graph.py)
- [src/aria/api/task_runtime.py](src/aria/api/task_runtime.py)
- [src/aria/api/routes/tasks.py](src/aria/api/routes/tasks.py)
- [src/aria/api/websocket/server.py](src/aria/api/websocket/server.py)
- [src/aria/core/safety/safety_gate.py](src/aria/core/safety/safety_gate.py)
- [src/aria/routing/constraints.py](src/aria/routing/constraints.py)
- [src/aria/core/eye/eye.py](src/aria/core/eye/eye.py)
- [frontend/src/stores/agent-store.ts](frontend/src/stores/agent-store.ts)
- [frontend/src/components/organisms/task-control-panel.tsx](frontend/src/components/organisms/task-control-panel.tsx)
- [tests/unit/api/test_task_runtime.py](tests/unit/api/test_task_runtime.py)
- [tests/integration/test_tasks_domain_resolution.py](tests/integration/test_tasks_domain_resolution.py)
- [tests/integration/test_websocket.py](tests/integration/test_websocket.py)
- [tests/unit/core/test_etac.py](tests/unit/core/test_etac.py)
- [frontend/tests/hitl-safety-contract.test.mjs](frontend/tests/hitl-safety-contract.test.mjs)
- [Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md)

The repository was already heavily dirty. Existing unrelated changes, generated
artifacts, historical evidence, and pre-existing edits in shared files such as
`planner.py` and `executor.py` were preserved and not reverted.

## 3. Controlled Demo Contract

| Contract item | Supported value |
|---|---|
| Goal | Exact normalized goal shown in the Executive Verdict; appended instructions do not match |
| Domain | Explicit UI/API `generic`; preserved as Brain, Planner, and Observer domain |
| Allowed browser target | Root `https://example.com` / `https://example.com/` only; no subpath, query, fragment, credentials, alternate port, or alternate host |
| Plan | `step_1: web.navigate` then `step_2: web.extract(mode=title)` |
| Allowed actions | One navigation and one title read |
| Forbidden actions | Click, fill, submit, login, job apply, form action, irreversible external action |
| HITL | Manual approval required for navigation confirmation; timeout/late response remains fail-closed |
| Completion | Allowed only with non-empty title, exact safe URL, existing evidence manifest, and successful hash verification |
| Final result schema | `{title, url, status, evidence}` plus multiline `last_response` |
| Evidence | Durable Hand evidence bundle containing manifest, hashes, summary, redaction report, and compact result |
| Memory | Cross-session semantic memory read and advisory semantic-policy lookup are explicitly skipped |
| QLoRA | Idle and unused |
| MCP | A local time MCP server connected, but MCP was not required or selected for the browser workflow |
| Teacher/Judge | No Teacher/Judge loop was relied on; `judge_approved=True` in safety metadata is a legacy alias set by scoped HITL approval |
| Broad autonomy | Not supported by this contract |

### Runtime Flow

```text
User
  -> Next.js UI / WebSocket start command (domain=generic)
  -> shared task runtime
  -> Brain graph
  -> deterministic PlannerNode
  -> ObserverNode / real Eye
  -> deterministic ReasonerNode
  -> ExecutorNode
  -> ETAC routing + Policy Wall + SafetyGate
  -> manual HITL pause/resume for web.navigate
  -> real HandExecutor + BrowserAdapter
  -> Eye observation
  -> real HandExecutor + BrowserAdapter web.extract(title)
  -> evidence bundle verification
  -> bounded REST/WS terminal result
  -> Dashboard and Task View
```

## 4. Active Capabilities in the Demo

| Capability | Runtime status | Advisory/disabled | Evidence/artifacts | Notes |
|---|---|---|---|---|
| UI task start and domain selector | **Active** | Only `Auto` delegates routing | Playwright trace/snapshots | Explicit `Generic` reached backend |
| FastAPI task/HITL APIs | **Active** | None for scoped flow | Post-HITL HTTP `200`; durable task GET | Result retained after completion |
| WebSocket lifecycle | **Active** | None for scoped flow | UI activity and trace | Start/ack/HITL/result lifecycle visible |
| Brain graph | **Active** | Generic broad autonomy not claimed | Backend log | Completed only after postcondition |
| PlannerNode | **Active, deterministic template** | LLM planning and semantic memory skipped | Plan tests and log | Exactly two read-only steps |
| ObserverNode / Eye | **Active** | VLM output is advisory input | `Observation created elements=2` | Null coordinates hardened |
| ReasonerNode | **Active, deterministic** | Model-based reasoning bypassed for exact contract | Unit test | Executes next controlled step |
| ExecutorNode | **Active** | Semantic-policy lookup skipped | Backend log | Still runs ETAC/Hand/safety |
| ETAC / FinalDecider | **Active** | Tool suggestion did not override planner title extraction | Backend log | Safety exception fails closed |
| Policy Wall / SafetyGate | **Active** | Domain-policy layering has a known inconsistency | HITL block evidence and log | Manual approval required |
| HITL | **Active, manual** | Timeout auto-approval disabled | UI trace, POST log, timeout tests | Same task resumes after approval |
| HandExecutor | **Active, real** | No fake external adapter | Evidence bundles | Policy/sandbox/evidence wrappers active |
| BrowserAdapter | **Active, real** | No click/fill/submit | Final title and URL | Chromium context does not configure `ignore_https_errors` |
| Evidence pack/bundle | **Active** | None | Three valid manifests for final run | Initial HITL block is retained as failure evidence |
| Stop control | **Active at runtime boundary** | Cannot preempt an in-flight adapter call | Unit test and earlier stopped run | Suppresses terminal completion after accepted stop |
| MCP | **Connected but not required** | Browser task did not depend on it | Health/log | Local time server only |
| QLoRA | **Idle** | Unused | UI health | Four queued items; no runtime adapter proof |
| Cross-session semantic memory | **Disabled by exact contract** | Global Qdrant mismatch unresolved | Controlled plan metadata/log | Working memory still clears at end |
| Teacher/Judge / advanced learning | **Not relied on** | Advisory/scaffold outside demo | No loop evidence in final log | Not part of verdict |

## 5. Domain Propagation Result

| Boundary | Observed value |
|---|---|
| UI selection before start | `Generic` |
| UI activity log | `Task start command sent (domain: generic)` |
| Backend Brain start | `domain=generic` |
| Planner start | `domain=generic` |
| Observer/Eye creation | `domain=generic` |
| Job-apply drift | Not observed in authoritative run |

Frontend behavior now preserves every explicit domain selection and delegates
only `Auto`. Backend domain normalization remains deterministic for non-demo
requests, but this verdict covers only explicit `generic`.

## 6. Completion Semantics Result

The controlled postcondition runs before generic artifact completion checks:

1. Task must already be a completion candidate.
2. Goal must exactly match the controlled contract.
3. Final result must contain a non-empty title.
4. Final URL must be the HTTPS root of `example.com`.
5. Evidence manifest must exist.
6. Evidence bundle hashes must verify.

If any requirement is missing, the state becomes:

```text
task_status: failed
error_code: controlled_demo_result_invalid
error_details.failures: explicit missing/invalid fields
```

Unit coverage proves both verified success and fail-closed missing
title/evidence. Navigation success alone cannot complete this controlled task.

## 7. Result Visibility Result

The authoritative REST result was:

```json
{
  "status": "completed",
  "hitl_pending": false,
  "hitl_response": "approve",
  "last_response": "Title: Example Domain\nURL: https://example.com/\nStatus: completed\nEvidence: data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json",
  "result": {
    "title": "Example Domain",
    "url": "https://example.com/",
    "status": "completed",
    "evidence": "data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json"
  }
}
```

The shared task runtime persists only bounded fields:

- `last_response`
- `result`
- `evidence_bundle_ref`

It intentionally does not copy the full Brain state into the UI task record.
The Task View still says `No active task` after terminal completion, but it now
also retains and presents the final result instead of showing only that empty
state.

Artifacts:

- [final-postscope-task-view.png](output/playwright/controlled_live_demo_20260604/final-postscope-task-view.png)
- [final-postscope-dashboard.png](output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.png)
- [final-postscope-task-view.snapshot.yml](output/playwright/controlled_live_demo_20260604/final-postscope-task-view.snapshot.yml)
- [final-postscope-dashboard.snapshot.yml](output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.snapshot.yml)

## 8. HITL Safety Result

Authoritative timeline:

| Time (`+03:30`) | Event |
|---|---|
| `18:21:16` | Brain started with exact goal and `domain=generic` |
| `18:21:21` | HITL request created: `risk_confirmation_required` |
| `18:22:23` | Human clicked approve; UI/API submitted `POST /api/tasks/iws043kl/hitl` |
| `18:22:23` | Same scoped HITL response received and navigation resumed |
| `18:22:46` | Brain completed after navigation, Eye observation, extraction, and evidence |

The downstream confirmation log now says:

```text
Confirmation gate satisfied by configured approval context
auto_approve=False
automation_mode=False
phase2_approved=True
recent_human_approval=True
```

That downstream allowance is the consumption of the already-manual scoped HITL
approval, not a timeout or hidden automatic approval.

Fail-closed timeout coverage:

- Frontend contract proves timeout never auto-approves.
- Frontend preserves backend timeout rather than clamping to 60 seconds.
- HITLNode timeout persists `expired`.
- Late responses to expired decisions are ignored.
- Timeout worker marks expired decisions and does not reprocess non-pending
  decisions.

## 9. ETAC / Safety Gate Result

Routing-time safety now uses a side-effect-free check. If that check raises,
ETAC returns:

```text
passed: false
constraint_type: SAFETY_UNAVAILABLE
```

The authoritative log has zero matches for:

- `Safety gate unavailable`
- `defaulting to pass`
- `Auto-confirming medium/high risk action`

The safe navigation still required manual HITL. Policy layers are not fully
harmonized: DomainPolicy logs an initial default block, then a scoped
user-requested-domain allowance permits `example.com` for this `generic` task.
This is acceptable for the exact demo but should be consolidated before public
beta.

## 10. Qdrant / Memory Result

For the exact controlled contract:

- Planner cross-session semantic memory read: `skipped_by_contract`
- Executor advisory semantic-policy lookup: `skipped_by_contract`
- Working memory: active during run and cleared after completion
- QLoRA: idle and unused

The authoritative log has zero matches for `Wrong input: Vector dimension`.

This is containment, not a global Qdrant fix. The repository-level
`aria_semantic` collection/config dimension mismatch remains a blocker for
broader semantic-memory use.

## 11. Stop Semantics Result

Runtime now checks the persisted stop flag:

1. before invoking Brain; and
2. after Brain returns, before exposing terminal completion.

An accepted stop becomes `cancelled` / `stop_requested` and cannot later be
normalized to `completed`. WebSocket start clears stale pause/stop flags for the
new execution.

Known limitation: this boundary cannot preempt a browser/adapter call already
in flight. It guarantees terminal-state suppression after the stop is observed,
not immediate operating-system-level cancellation. Stop also depends on the
Redis state store being available.

## 12. Live Demo Rerun Evidence

### Authoritative Run

| Field | Value |
|---|---|
| Backend URL | `http://127.0.0.1:8000` |
| Frontend URL | `http://127.0.0.1:3000` |
| Task/run ID | `iws043kl` |
| Execution ID | `exec_b0d4cc55ba4c` |
| Trace ID | `fa7b976c-30f1-4516-9b6b-437e3db7ed56` |
| Domain | `generic` |
| Final status | `completed` |
| Final title | `Example Domain` |
| Final URL | `https://example.com/` |
| Pending HITL after run | `0` |
| Final evidence | [manifest.json](data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json) |
| Evidence verification | `ok=True`, `checked_count=3`, `missing=[]`, `hash_mismatches=[]` |
| Browser console | `0` errors, `0` warnings |

### Evidence Bundles

All three authoritative-run manifests independently verified:

| Purpose | Manifest | Result |
|---|---|---|
| Initial navigation blocked for HITL | [evb_fbd6d199e014c4a2/manifest.json](data/artifacts/evidence/2026-06-04/iws043kl/step_1/evb_fbd6d199e014c4a2/manifest.json) | Valid; 4 checked artifacts; expected recoverable `Human confirmation required` evidence |
| Approved real navigation | [evb_2b10f670abf8e5c8/manifest.json](data/artifacts/evidence/2026-06-04/iws043kl/step_1/evb_2b10f670abf8e5c8/manifest.json) | Valid; 3 checked artifacts; title and URL present |
| Final real title extraction | [evb_83d6aa01299f91dc/manifest.json](data/artifacts/evidence/2026-06-04/iws043kl/step_2/evb_83d6aa01299f91dc/manifest.json) | Valid; 3 checked artifacts; authoritative final result |

The initial failed step evidence is expected and retained: Hand first returned a
recoverable `require_human` result before manual approval. It is not a hidden
browser or extraction failure.

### Runtime and Browser Artifacts

- Artifact exists: [backend_postscope.stdout.log](reports/controlled_live_demo_stabilization_20260604/backend_postscope.stdout.log), authoritative backend runtime log.
- Artifact exists: [backend_postscope.stderr.log](reports/controlled_live_demo_stabilization_20260604/backend_postscope.stderr.log), startup/deprecation log.
- Artifact exists: [final-postscope.trace](output/playwright/controlled_live_demo_20260604/final-postscope.trace), Playwright UI trace.
- Artifact exists: [final-postscope.network](output/playwright/controlled_live_demo_20260604/final-postscope.network), Playwright network log.
- Artifact exists: [final-postscope-dashboard.png](output/playwright/controlled_live_demo_20260604/final-postscope-dashboard.png), final Dashboard result.
- Artifact exists: [final-postscope-task-view.png](output/playwright/controlled_live_demo_20260604/final-postscope-task-view.png), final Task View result.

### Live-Run Progression

| Run | Outcome | Classification |
|---|---|---|
| `4ua6w7h9` | Semantic-policy/Mem0 path stalled with Qdrant mismatch; manually stopped; terminal completion suppressed | Failed/stopped diagnostic run |
| `ik8qlp10` | Completed with valid result/evidence; exposed caught Eye null-coordinate error | Superseded diagnostic success |
| `elnq7qzv` | Clean completion after Eye fix; before final exact-scope and log hardening | Superseded clean success |
| `iws043kl` | Completed after all scoped fixes and adversarial scope tightening | **Authoritative proof** |

## 13. Tests and Commands

All commands ran from `D:\Projects\ARIA` unless another directory is shown.

### Final Verification Matrix

| Command/scope | Result |
|---|---|
| Demo-critical `py_compile` over changed Python modules/tests | **Pass** |
| Final combined Brain/API/WS/ETAC/Eye/Hand/Policy/HITL/evidence pytest slice | **118 passed** |
| Final controlled-goal + SafetyGate + ETAC slice after scope tightening | **41 passed** |
| Corrected E2E full workflow + HITL + Hand domain guard + MCP browser smoke | **8 passed**, 0 skipped |
| Required API + Eye-to-Hand firewall integration slice | **22 passed** |
| Corrected Hand + BrowserAdapter + API MCP bootstrap + all unit MCP slice | **98 passed** |
| Earlier Brain resilience/observe/executor + HITL slice | **59 passed** |
| Earlier Hand/Policy/evidence slice | **34 passed** |
| Earlier executor controlled semantic-policy containment slice | **37 passed** |
| Earlier Eye regression slice | **5 passed** |
| Frontend `npm run test` | **20 Node tests + 3 Vitest tests passed** |
| Frontend `npm run lint` | **Pass** |
| Frontend `npm run build` | **Pass**, 13 static pages generated |
| `scripts/ci/check_phase9_contracts.py` | **Pass**, no errors |
| Default imports from repo and `C:\Users\paran` | **Pass**, both resolve to `D:\Projects\ARIA\src\aria\__init__.py` |
| Active WorkFinder path scan | **Pass**, `NO_ACTIVE_WORKFINDER_MATCHES` |
| Scoped `git diff --check` | **Pass**, line-ending warnings only |
| Docker Redis/Qdrant/Redpanda preflight | **Pass**, all healthy |
| Authoritative final evidence verification | **Pass**, 3/3 checked |
| All authoritative run manifests verification | **Pass**, 3 valid manifests |

### Exact Core Commands

```powershell
docker compose up -d redis qdrant redpanda
docker compose ps
```

Result: Redis, Qdrant, and Redpanda remained running and healthy.

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py tests\integration\test_websocket.py tests\unit\core\test_etac.py tests\unit\core\eye\test_eye.py tests\unit\core\eye\test_models.py tests\integration\test_eye.py tests\unit\core\test_hand_executor.py tests\integration\test_hand_evidence_pack.py tests\unit\core\artifacts\test_evidence_bundle.py tests\unit\core\policy_wall\test_policy_engine.py tests\unit\core\policy_wall\test_action_firewall.py tests\unit\test_safety_gate.py tests\unit\test_hitl_node.py tests\unit\hitl\test_timeout_worker.py -q --tb=short
```

Result: `118 passed`.

```powershell
$env:ARIA_RUN_E2E='1'
.\.venv\Scripts\python.exe -m pytest tests\e2e\test_full_workflow.py tests\e2e\test_hitl_e2e.py tests\e2e\test_hand_runtime_domain_guard.py tests\integration\test_mcp_browser_smoke.py -q -rs --tb=short
```

Result: `8 passed`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests\integration\test_api.py tests\integration\test_phase4_eye_to_hand_firewall_safe_path.py -q --tb=short
```

Result: `22 passed`.

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\core\test_hand_executor.py tests\unit\adapters\test_browser_adapter.py tests\unit\api\test_tasks_mcp_bootstrap.py tests\unit\mcp -q --tb=short
```

Result: `98 passed`.

```powershell
cd frontend
npm run test
npm run lint
npm run build
```

Results: `20` Node tests and `3` Vitest tests passed; lint passed; production
build passed and generated 13 pages.

```powershell
.\.venv\Scripts\python.exe scripts\ci\check_phase9_contracts.py
```

Result: `"pass": true`, no errors.

```powershell
.\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
Push-Location C:\Users\paran
D:\Projects\ARIA\.venv\Scripts\python.exe -c "import aria; print(aria.__file__)"
Pop-Location
```

Result: both imports resolved to `D:\Projects\ARIA\src\aria\__init__.py`;
`PYTHONPATH` was empty.

```powershell
rg -n 'D:\\Projects\\WorkFinder|D:/Projects/WorkFinder' src config scripts frontend --glob '!**/node_modules/**' --glob '!**/.next/**' --glob '!**/*.md'
```

Result: no active matches.

### Failed or Corrected Command References

No final verification test failed, and no final corrected slice was skipped.
Two requested/historical paths were stale:

1. `tests\e2e\test_mcp_browser.py` does not exist. The first E2E invocation
   collected `0` items and failed with file-not-found. It was corrected to
   `tests\integration\test_mcp_browser_smoke.py`; corrected result: `8 passed`.
2. `tests\unit\api\test_tools_and_evals_routes.py` and
   `tests\unit\mcp\test_manager.py` do not exist. That requested slice collected
   `0` items and failed with file-not-found. It was corrected to
   `tests\unit\api\test_tasks_mcp_bootstrap.py` plus all existing
   `tests\unit\mcp`; corrected result: `98 passed`.

### Warnings Not Hidden

- Host environment has `NODE_TLS_REJECT_UNAUTHORIZED=0`; Playwright CLI emitted
  an insecure-TLS warning on each invocation. The real BrowserAdapter uses a
  Chromium context without `ignore_https_errors`, but this inherited host
  setting must be removed before public beta.
- Frontend Node tests warn that several helper `.js` modules do not declare a
  package module type.
- Backend stderr contains a `websockets.legacy` handler deprecation warning.
- Scoped `git diff --check` reports LF-to-CRLF conversion warnings.
- UI metrics still display zero despite the completed run.

## 14. Remaining Risks

### Acceptable for This Controlled Demo

- Exact-goal deterministic planner/reasoner path bypasses broad autonomy.
- Cross-session semantic memory and advisory semantic policy are skipped.
- Local MCP time server may connect but is not required.
- HITL block creates a valid recoverable failure evidence bundle before the
  approved navigation evidence.
- Stop cannot interrupt an adapter already mid-call but prevents later terminal
  completion after the stop flag is observed.

### Must Fix Before Public Beta

- Remove inherited `NODE_TLS_REJECT_UNAUTHORIZED=0` and prove the full demo in a
  clean environment.
- Align DomainPolicy, Policy Wall, and user-requested-domain override semantics.
- Fix the global Qdrant embedding-dimension mismatch rather than bypass it.
- Rename or separate legacy `judge_approved` metadata from real Teacher/Judge
  execution.
- Make stop cancellation preemptible or present its bounded semantics more
  explicitly in UI.
- Make completed-task history first-class rather than displaying a final result
  inside a `No active task` state.
- Correct stale test paths in runbooks.
- Fix UI metrics and high-volume screenshot-streaming log noise.
- Remove Node module-type and WebSocket deprecation warnings.

### Must Fix Before Full ARIA Vision

- Prove broad Planner/Reasoner/Executor behavior without a deterministic
  controlled template.
- Prove semantic memory, learning, Teacher/Judge, world model, adaptive policy,
  and QLoRA runtime effects with rollback/replay evidence.
- Prove arbitrary-domain safety, desktop automation, irreversible-action policy,
  and production authentication/authorization.
- Establish clean-worktree release reproducibility and full current CI/soak/load
  gates.

## 15. Reproducibility, Risk, and Rollback

### Reproducibility

The final result is reconstructable from:

- Backend log with run ID, HITL request/response, capability calls, observation,
  and terminal state.
- Playwright trace/network/snapshots/screenshots.
- Three independently verified Hand evidence manifests.
- Durable REST/WS result fields containing evidence reference, execution ID,
  step ID, trace ID, and run ID.

### Network Use

The only intentional external browser target was `https://example.com`, as
explicitly required by the task. No form, login, click, job application, or
irreversible external action occurred.

### Rollback

No schema migration or destructive repository operation was performed. Rollback
is file-level: revert the scoped product/test changes listed in Section 2 and
remove the controlled demo report/artifacts. The exact-goal matcher already
limits exposure; non-matching tasks do not enter the controlled template.

## 16. Status and Next Step

### Done

- Exact controlled contract
- Domain preservation
- Manual HITL proof
- ETAC fail-closed behavior
- Completion postcondition
- Durable visible result
- Qdrant mismatch removed from critical path
- Stop terminal suppression
- Eye null-coordinate hardening
- Real post-hardening browser/Hand rerun
- Evidence verification

### In Progress / Ambiguous

- Global semantic-memory/Qdrant health
- Unified domain-policy semantics
- Immediate stop preemption
- Completed-task history UX
- Clean host TLS environment

### Planned / Follow-up

- Proceed to `Demo Script and Presentation Pack` for this exact contract.
- Repeat stabilization rather than presenting if any prompt, domain, action,
  service configuration, or target URL differs.
- Do not claim public beta or broad ARIA readiness from this checkpoint.

