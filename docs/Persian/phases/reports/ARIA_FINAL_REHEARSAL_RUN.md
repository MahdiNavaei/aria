# ARIA Final Rehearsal Run

- **Checkpoint:** `[64] Final Rehearsal Run`
- **Rehearsal date:** `2026-06-04`, Asia/Tehran (`+03:30`)
- **Baseline:** `[63] Demo Script and Presentation Pack`
- **Fresh task/run ID:** `u3n4cy0m`
- **Headline verdict:** `FINAL_REHEARSAL_PASSED_WITH_WARNINGS`
- **Final recommendation:** `Ready for Private Technical Presentation`

## 1. Executive Verdict

### Verdict: `FINAL_REHEARSAL_PASSED_WITH_WARNINGS`

The checkpoint `[63]` controlled-demo pack was followed to execute a fresh live
UI rehearsal of the exact allowed workflow. The run completed through the real
Next.js UI, WebSocket/FastAPI runtime, Brain, deterministic controlled planner,
Eye, HandExecutor, real BrowserAdapter, manual HITL, visible terminal result,
and independently verified evidence bundles.

The fresh result was:

```text
Task/run ID: u3n4cy0m
Title: Example Domain
URL: https://example.com/
Status: completed
Evidence: data/artifacts/evidence/2026-06-04/u3n4cy0m/step_2/evb_59de5738338a5b68/manifest.json
```

The rehearsal passed every mandatory controlled-demo contract condition:

- Explicit `Generic` was selected and runtime logs stayed `domain=generic`.
- The submitted goal was the full exact normalized controlled goal.
- HITL request `risk_u3n4cy0m_web.navigate` was inspected before approval.
- A visible UI approval button was manually clicked once.
- Backend logs prove `auto_approve=False` and `automation_mode=False`.
- Real `BrowserAdapter` executed both `web.navigate` and `web.extract`.
- The only external browser target was `https://example.com/`.
- UI Task View and Dashboard displayed the title, URL, completed status, and
  fresh manifest path.
- All three fresh evidence manifests verified with no missing files or hash
  mismatches.
- The final title-extraction evidence contains `Example Domain` and the exact
  root URL.
- The final forbidden-signature scan returned zero matches.

The warnings do not invalidate the exact controlled rehearsal, but they must
remain visible:

- Inherited host `NODE_TLS_REJECT_UNAUTHORIZED=0`.
- Frontend dev-server request timeout/retry messages.
- Next.js dev cross-origin warning.
- Backend WebSocket legacy-handler deprecation warning.
- UI metrics and completed-task history remain partial.

This verdict does not establish arbitrary browsing, clicking, form submission,
login, job apply, QLoRA runtime use, broad self-improvement, broad planner
autonomy, public beta, production, or full ARIA readiness.

## 2. Fresh Run Summary

| Field | Fresh rehearsal result |
|---|---|
| Task/run ID | `u3n4cy0m` |
| Final execution ID | `exec_b550f8d3aa63` |
| Final trace ID | `9353858e-4ff0-4b21-93f4-f58cb57831a2` |
| Domain | `generic` throughout the demo-critical path |
| Title | `Example Domain` |
| URL | `https://example.com/` |
| Status | `completed` |
| Final evidence | [manifest.json](data/artifacts/evidence/2026-06-04/u3n4cy0m/step_2/evb_59de5738338a5b68/manifest.json) |
| Backend URL | `http://127.0.0.1:8000` |
| Frontend URL | `http://127.0.0.1:3000` |
| HITL | Manual UI inspection and click; fail-closed request created first |
| BrowserAdapter / HandExecutor | Real; no fake adapter or API-only harness |
| Browser console | `0` errors, `0` warnings |
| Pending HITL after completion | `0` |
| QLoRA | Idle and unused |
| Cross-session semantic retrieval | Skipped by the exact controlled contract |
| Product code changes | None |

Exact submitted goal:

```text
Navigate to https://example.com and report the page title. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.
```

The UI was first given a multiline value, but Playwright CLI truncated it to
the first line. This was detected in the pre-submit snapshot. No task had been
started. The field was corrected to the full exact normalized goal and
reverified before clicking Start.

## 3. Preflight Result

### Required Preflight

```powershell
.\scripts\demo\run_controlled_live_demo_preflight.ps1
```

Initial result before fresh service restart:

```text
9 PASS, 1 WARN, 0 FAIL
```

Warning:

- `NODE_TLS_REJECT_UNAUTHORIZED=0`

The first preflight immediately after starting the fresh Next.js dev server
returned:

```text
8 PASS, 2 WARN, 0 FAIL
```

The extra warning was frontend unreachability while Next.js compiled. A direct
HTTP check subsequently returned `200`. Final preflight after the completed
workflow returned:

```text
9 PASS, 1 WARN, 0 FAIL
```

Final preflight artifact:

- [final_preflight.log](reports/final_rehearsal_20260604/final_preflight.log)

Final checks passed:

- Editable `aria` import resolved to `D:\Projects\ARIA\src\aria\__init__.py`.
- Docker engine was reachable.
- Redis, Qdrant, and Redpanda were healthy.
- Backend and frontend were reachable.
- Active runtime/config/script WorkFinder scan returned no matches.
- Checkpoint `[62]` authoritative evidence still verified.

## 4. Service Health

### Docker / Data Plane

Commands:

```powershell
docker compose up -d redis qdrant redpanda
docker compose ps
```

Result:

| Service | Result |
|---|---|
| Redis | `Up`, `healthy` |
| Qdrant | `Up`, `healthy` |
| Redpanda/Kafka | `Up`, `healthy` |

### Backend

Canonical start command:

```powershell
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
```

Health results:

| Endpoint | Result |
|---|---|
| `/health/` | HTTP `200`, `{"status":"ok"}` |
| `/health/live` | HTTP `200`, `{"status":"alive"}` |
| `/health/ready` | HTTP `200`, overall `healthy` |
| `/api/hitl/pending_count` before task | HTTP `200`, count `0` |
| `/api/hitl/pending_count` after task | HTTP `200`, count `0` |

Ready checks reported Redis, Kafka, Ollama, and disk healthy. The memory check
was `unknown` because `tracemalloc` was not enabled; overall readiness remained
healthy.

Artifacts:

- [backend.stdout.log](reports/final_rehearsal_20260604/backend.stdout.log)
- [backend.stderr.log](reports/final_rehearsal_20260604/backend.stderr.log)
- [health_root.json](reports/final_rehearsal_20260604/health_root.json)
- [health_live.json](reports/final_rehearsal_20260604/health_live.json)
- [health_ready.json](reports/final_rehearsal_20260604/health_ready.json)
- [hitl_pending_count.json](reports/final_rehearsal_20260604/hitl_pending_count.json)

### Frontend

Canonical start command:

```powershell
Set-Location D:\Projects\ARIA\frontend
npm run dev
```

Result:

- Next.js `15.5.12` started and became ready.
- Frontend HTTP request returned `200`.
- Dashboard, HITL Center, Task View, and final Dashboard rendered.
- Browser console remained at `0` errors and `0` warnings.

Artifacts:

- [frontend.stdout.log](reports/final_rehearsal_20260604/frontend.stdout.log)
- [frontend.stderr.log](reports/final_rehearsal_20260604/frontend.stderr.log)
- [browser-console.log](output/playwright/final_rehearsal_20260604/browser-console.log)

## 5. UI Execution Timeline

| Time (`+03:30`) | Event |
|---|---|
| `21:32:40` | Fresh backend startup completed; HITL timeout worker and Redis state store initialized |
| `21:32`-`21:34` | Fresh Next.js dev server started and compiled Dashboard |
| `21:34:46` | Isolated headed Playwright session `aria64` opened; browser console had zero errors/warnings |
| `21:37:47` | UI Start clicked after `Generic` and the full exact normalized goal were verified |
| `21:37:48` | Server acknowledged the UI start command |
| `21:38:00` | Brain and Planner started with `domain=generic` |
| `21:38:05` | Real BrowserAdapter and Hand initialized |
| `21:38:07` | HITL request `risk_u3n4cy0m_web.navigate` created |
| `21:38`-`21:39` | Request inspected in API and HITL Center; pending state/screenshots preserved |
| `21:39:46` | Visible UI approval button manually clicked; `POST /api/tasks/u3n4cy0m/hitl` returned `200` |
| `21:39:47` | Approval context consumed with `auto_approve=False`, `automation_mode=False`; real navigation started |
| `21:39:52` | Real navigation completed at `https://example.com/` |
| `21:40:02` | Eye observation completed with `elements=2`; real title extraction executed |
| `21:40:03` | Brain completed run `u3n4cy0m` |
| `21:40:06` | Fresh REST task result observed as `completed` |
| After completion | Task View and Dashboard showed title, URL, status, and evidence; pending HITL count returned `0` |

The Activity Log visibly recorded:

```text
Task start command sent (domain: generic)
HITL response accepted via API: approve
```

## 6. HITL Proof

Fresh request:

```json
{
  "request_id": "risk_u3n4cy0m_web.navigate",
  "reason": "risk_confirmation_required",
  "risk_level": "medium",
  "task_id": "u3n4cy0m",
  "context": {
    "capability": "web.navigate",
    "parameters": {
      "url": "https://example.com"
    }
  },
  "timeout": 300
}
```

Manual/fail-closed proof:

- Hand first returned recoverable `require_human` evidence.
- HITL Center showed one pending decision and the same request ID.
- The request was inspected through both UI and API before approval.
- The visible `approve (default)` button was manually clicked once.
- Backend received `POST /api/tasks/u3n4cy0m/hitl` with HTTP `200`.
- Same request ID resumed.
- Backend logged:

```text
auto_approve=False
automation_mode=False
phase2_approved=True
recent_human_approval=True
```

- Final API state recorded `hitl_response=approve`, `hitl_pending=false`.
- Final pending HITL count was `0`.
- No auto-approval signature appeared in the final log scan.

Primary proof artifacts:

- [hitl-before-approval.png](output/playwright/final_rehearsal_20260604/hitl-before-approval.png)
- [hitl-before-approval.snapshot.yml](output/playwright/final_rehearsal_20260604/hitl-before-approval.snapshot.yml)
- [pending-hitl-dashboard.png](output/playwright/final_rehearsal_20260604/pending-hitl-dashboard.png)
- [positive_runtime_signatures.log](reports/final_rehearsal_20260604/positive_runtime_signatures.log)

## 7. Evidence Verification

### Fresh Evidence Bundles

| Purpose | Manifest | Verification |
|---|---|---|
| Initial navigation blocked for HITL | [evb_62ecb0622544100e/manifest.json](data/artifacts/evidence/2026-06-04/u3n4cy0m/step_1/evb_62ecb0622544100e/manifest.json) | `ok=True`, 4 checked, no missing/mismatch |
| Approved real navigation | [evb_6305c8c7d4318179/manifest.json](data/artifacts/evidence/2026-06-04/u3n4cy0m/step_1/evb_6305c8c7d4318179/manifest.json) | `ok=True`, 3 checked, no missing/mismatch |
| Final real title extraction | [evb_59de5738338a5b68/manifest.json](data/artifacts/evidence/2026-06-04/u3n4cy0m/step_2/evb_59de5738338a5b68/manifest.json) | `ok=True`, 3 checked, no missing/mismatch |

Final title-extraction compact result:

```json
{
  "status": "ok",
  "title": "Example Domain",
  "current_url": "https://example.com/"
}
```

The final manifest:

- Exists under the fresh run ID `u3n4cy0m`.
- Identifies `step_2`, `web.extract`, and producer `hand.web`.
- Lists and verifies `evidence_pack.json`, `observation_summary.json`, and
  `result_payload_compact.json`.
- Has no missing files or hash mismatches.
- Records evidence quality score `0.8`.

Verification artifacts:

- [evidence_verification.json](reports/final_rehearsal_20260604/evidence_verification.json)
- [contract_verification.json](reports/final_rehearsal_20260604/contract_verification.json)
- [final_task_result.json](reports/final_rehearsal_20260604/final_task_result.json)

Contract verification returned `ok=true` for all 15 checks, including exact
title/URL, fresh manifest/run ID, HITL evidence, manual approval log proof, real
BrowserAdapter navigate/extract proof, and generic domain proof.

## 8. Safety / Bad Signature Scan

Scanned:

- Backend stdout/stderr
- Frontend stdout/stderr
- Browser console log

The scan used structured action/capability patterns so the controlled goal's
literal phrases such as `Do not click anything` did not create false positives.

| Signature | Matches |
|---|---:|
| `Safety gate unavailable` | 0 |
| `defaulting to pass` | 0 |
| `Wrong input: Vector dimension` | 0 |
| `Traceback` | 0 |
| `Eye traceback` | 0 |
| `job_apply` domain drift | 0 |
| Automatic HITL approval signatures | 0 |
| Forbidden click/fill/submit/login/apply capability signatures | 0 |

Artifact:

- [bad_signature_scan.json](reports/final_rehearsal_20260604/bad_signature_scan.json)

Positive runtime signatures proved:

- Brain and Planner `domain=generic`
- HITL request creation
- UI/API manual approval POST
- Same-request HITL response
- `auto_approve=False`, `automation_mode=False`
- Real `BrowserAdapter` navigation
- Eye observation with two elements
- Real `BrowserAdapter` extraction
- Brain terminal completion

## 9. Screenshots and Artifacts

### Browser / UI

- [initial-dashboard.png](output/playwright/final_rehearsal_20260604/initial-dashboard.png)
- [pre-submit-dashboard.png](output/playwright/final_rehearsal_20260604/pre-submit-dashboard.png)
- [pending-hitl-dashboard.png](output/playwright/final_rehearsal_20260604/pending-hitl-dashboard.png)
- [hitl-before-approval.png](output/playwright/final_rehearsal_20260604/hitl-before-approval.png)
- [final-task-view.png](output/playwright/final_rehearsal_20260604/final-task-view.png)
- [final-dashboard.png](output/playwright/final_rehearsal_20260604/final-dashboard.png)
- [hitl-before-approval.snapshot.yml](output/playwright/final_rehearsal_20260604/hitl-before-approval.snapshot.yml)
- [final-task-view.snapshot.yml](output/playwright/final_rehearsal_20260604/final-task-view.snapshot.yml)
- [final-dashboard.snapshot.yml](output/playwright/final_rehearsal_20260604/final-dashboard.snapshot.yml)
- [final-rehearsal.trace](output/playwright/final_rehearsal_20260604/final-rehearsal.trace)
- [final-rehearsal.network](output/playwright/final_rehearsal_20260604/final-rehearsal.network)
- [browser-console.log](output/playwright/final_rehearsal_20260604/browser-console.log)

### Runtime / Verification

- [backend.stdout.log](reports/final_rehearsal_20260604/backend.stdout.log)
- [backend.stderr.log](reports/final_rehearsal_20260604/backend.stderr.log)
- [frontend.stdout.log](reports/final_rehearsal_20260604/frontend.stdout.log)
- [frontend.stderr.log](reports/final_rehearsal_20260604/frontend.stderr.log)
- [final_task_result.json](reports/final_rehearsal_20260604/final_task_result.json)
- [final_preflight.log](reports/final_rehearsal_20260604/final_preflight.log)
- [evidence_verification.json](reports/final_rehearsal_20260604/evidence_verification.json)
- [contract_verification.json](reports/final_rehearsal_20260604/contract_verification.json)
- [bad_signature_scan.json](reports/final_rehearsal_20260604/bad_signature_scan.json)
- [positive_runtime_signatures.log](reports/final_rehearsal_20260604/positive_runtime_signatures.log)

Each evidence bundle directory also contains its manifest, hashes, summary,
redaction report, evidence pack, observation summary, and compact result. The
expected initial HITL-block bundle additionally contains `execution_error.json`.

## 10. Warnings and Risks

### Acceptable for This Controlled Demo

- `NODE_TLS_REJECT_UNAUTHORIZED=0` was inherited and disclosed. It did not
  produce browser-console errors, but it remains a security warning.
- Frontend dev server logged repeated `Request timed out after 3000ms` retries.
  The affected target was not identified in stderr. The UI, API, HITL, result,
  and evidence path still completed successfully.
- Next.js dev server logged a future `allowedDevOrigins` cross-origin warning.
- Backend logged a `websockets.legacy` handler deprecation warning.
- MCP changed from disconnected to a connected local time server but was not
  required or selected for the browser workflow.
- The exact contract skips advisory semantic retrieval; global Qdrant dimension
  consistency is not fixed.
- The UI metrics remain zero and Task View still presents the terminal result
  under a `No active task` state.
- Stop remains bounded at runtime boundaries and cannot preempt an adapter call
  already in flight.

### Must Fix Before Public Beta

- Remove `NODE_TLS_REJECT_UNAUTHORIZED=0` and repeat proof in a clean host
  environment.
- Identify and resolve frontend dev/server request timeout and retry noise.
- Configure or remove the Next.js dev cross-origin warning.
- Update the deprecated WebSocket handler path.
- Resolve global Qdrant embedding-dimension consistency.
- Harmonize DomainPolicy, Policy Wall, and user-requested-domain semantics.
- Improve immediate stop/preemption and Redis-unavailable behavior.
- Make completed-task history/result presentation and UI metrics first-class.
- Establish clean-worktree release reproducibility and current release gates.

### Must Fix Before Broad ARIA Vision Claims

- Prove broad Planner/Reasoner/Executor behavior outside the deterministic exact
  contract without weakening safety.
- Prove governed memory, learning, Teacher/Judge, world-model, policy-learning,
  skill, and QLoRA behavior changes with replay and rollback evidence.
- Prove arbitrary-domain and irreversible-action safety separately.
- Prove production authentication, authorization, rate limits, and operational
  controls.

## 11. Final Recommendation

### `Ready for Private Technical Presentation`

The exact controlled-demo pack is repeatable on the prepared host and can be
shown in a private technical presentation with the warnings disclosed. The
presentation must use the exact goal, explicit `Generic`, root
`https://example.com/`, inspected manual HITL, and fresh evidence verification.

Any changed prompt, target, domain, action, approval mode, or capability
requires a new stabilization and rehearsal checkpoint. This result must not be
presented as public-beta, production, arbitrary-browser, or broad-autonomy
readiness.

## 12. Tests, Cleanup, and Reproducibility

Targeted tests after the live run:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py -q
```

Result: `21 passed`.

```powershell
Set-Location D:\Projects\ARIA\frontend
npm run test
npm run lint
```

Results:

- Node tests: `20 passed`, `0 failed`, `0 skipped`
- Vitest: `3 passed`
- ESLint: passed
- Existing module-type performance warnings remained in Node tests

Cleanup:

- Isolated Playwright session `aria64` was closed.
- Fresh backend and frontend rehearsal processes were stopped.
- Ports `3000` and `8000` were released.
- Redis, Qdrant, and Redpanda were left running and healthy because stopping
  them is optional in the runbook.
- No evidence, Docker volumes, or prior artifacts were deleted.

No full expensive suite was run because no product code changed. The fresh live
UI workflow, targeted contract tests, evidence verification, and structured log
scan are the scoped verification evidence for this checkpoint.
