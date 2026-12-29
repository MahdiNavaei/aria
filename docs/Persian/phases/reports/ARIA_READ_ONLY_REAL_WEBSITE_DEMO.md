# ARIA Phase 65 - Read-Only Real Website Demo

## 1. Executive Verdict

**Verdict: `DEMO_RUN_PASSED`**

ARIA completed one controlled, repeatable, read-only workflow against a real public
website:

- Target: `https://www.python.org/`
- Extracted field: visible page title, `Welcome to Python.org`
- Explicit UI domain: `Generic`
- Real runtime: Brain, deterministic Planner/Reasoner/Executor path, Eye,
  HandExecutor, and BrowserAdapter
- Human control: one inspected, visible, manual HITL approval before navigation
- External side effects: none
- Final evidence: all three fresh evidence bundles validate with no missing files
  or hash mismatches
- UI proof: Task View displayed the title, URL, completed status, and evidence path

This verdict is limited to the exact allowlisted Python.org root-page title contract.
It does not establish arbitrary browsing, clicking, form submission, login, job
application, QLoRA runtime adaptation, self-improvement, Teacher/Judge autonomy, or
production readiness.

## 2. Fresh Run Summary

| Field | Verified value |
|---|---|
| Task/run ID | `g0ovuyzi` |
| Goal | `Navigate to https://www.python.org/ and report the page title. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems.` |
| UI domain | `generic` |
| Target URL | `https://www.python.org/` |
| Extracted title | `Welcome to Python.org` |
| Final status | `completed` |
| HITL request | `risk_g0ovuyzi_web.navigate` |
| HITL response | `approve`, submitted manually in the visible UI |
| Final execution ID | `exec_ed83f861657b` |
| Final trace ID | `e606ed63-4fee-40df-bf3c-25e7eeca907a` |
| Final evidence manifest | [manifest.json](data/artifacts/evidence/2026-06-04/g0ovuyzi/step_2/evb_6eff0db6198fba9e/manifest.json) |
| Evidence quality | `0.8` |
| Pending HITL after completion | `0` |

Final persisted and UI-visible result:

```text
Title: Welcome to Python.org
URL: https://www.python.org/
Status: completed
Evidence: data/artifacts/evidence/2026-06-04/g0ovuyzi/step_2/evb_6eff0db6198fba9e/manifest.json
```

## 3. Controlled Contract and Implementation

The existing deterministic controlled-demo mechanism was extended with one additional
exact contract. No broad website allowlist, arbitrary URL support, policy bypass,
adapter replacement, or frontend behavior was introduced.

| File | Change | Safety property |
|---|---|---|
| [controlled_demo.py](src/aria/core/brain/controlled_demo.py) | Added an immutable exact Python.org contract alongside the existing example.com contract | Only the exact normalized goal, `python.org` domain, `www.python.org` host, HTTPS root path, and title extraction are accepted |
| [test_controlled_demo.py](tests/unit/core/brain/test_controlled_demo.py) | Added Python.org acceptance, rejection, cross-contract isolation, and verified-completion tests | Unknown goals, alternate paths, appended actions, and cross-site URL substitutions fail closed |

The deterministic plan remained exactly two steps:

1. `web.navigate` to `https://www.python.org`
2. `web.extract` with `mode=title`

The live demo did not fail and required no post-failure runtime fix. The contract
extension and tests were completed before the single live run.

## 4. Preflight Results

### Before Service Startup

The read-only preflight script produced `7 PASS`, `3 WARN`, `0 FAIL`.

| Check | Result |
|---|---|
| Repository import | PASS: `aria` resolved to `D:\Projects\ARIA\src\aria\__init__.py` |
| Docker engine | PASS: reachable, server `29.2.0` |
| Redis | PASS: healthy |
| Qdrant | PASS: healthy |
| Redpanda/Kafka | PASS: healthy |
| Active WorkFinder path drift | PASS: no active legacy references found |
| Prior authoritative evidence | PASS: `ok=true`, `checked_count=3` |
| Backend before startup | WARN: intentionally not reachable |
| Frontend before startup | WARN: intentionally not reachable |
| `NODE_TLS_REJECT_UNAUTHORIZED` | WARN: inherited parent process value was `0` |

Artifact: [preflight_before_services.log](reports/read_only_real_website_demo_20260604/preflight_before_services.log)

### After Service Startup

| Check | Result |
|---|---|
| Backend `/health/` | HTTP `200`, `{"status":"ok"}` |
| Backend `/health/live` | HTTP `200`, `{"status":"alive"}` |
| Backend `/health/ready` | HTTP `200`, overall `degraded` only because unused `aria-brain` Ollama probe timed out while warming |
| Redis readiness | healthy |
| Kafka readiness | healthy |
| Disk readiness | healthy |
| Memory readiness | unknown because `tracemalloc` was not enabled |
| Frontend | HTTP `200` |
| HITL pending before task | `0` |
| Target reachability | HTTP `200`; title observed as `Welcome to Python.org` |

The deterministic controlled path skipped semantic/model planning, so the unused
`aria-brain` readiness timeout did not alter the plan or result.

## 5. Runtime Architecture and Active Capabilities

| Capability | Runtime status | Advisory/disabled status | Evidence | Notes |
|---|---|---|---|---|
| UI/API | Active | None for this path | Task start, visible HITL, visible final result | Explicit `Generic` domain and exact goal verified before Start |
| Brain core | Active | Broad autonomous planning disabled by exact contract | Backend log and task result | Completed run `g0ovuyzi` |
| PlannerNode | Active, deterministic | Semantic memory and semantic policy retrieval skipped by contract | `template=controlled_page_title`; skip log entries | Produced only navigate and extract |
| ReasonerNode | Active, deterministic | No free-form model reasoning required | Controlled-demo tests and runtime progression | Executes next exact step |
| ExecutorNode | Active | Advisory semantic policy lookup skipped only for exact controlled steps | Backend log | Still routed through ETAC, FinalDecider, Hand, and safety gates |
| Policy Wall / domain policy | Active | Python.org is not in the broad allowlist | Default-block logged, then narrowly allowed as explicit user-requested `Generic` domain | Exact contract and HITL bounded the override |
| ETAC / FinalDecider | Active | Teacher/Judge is not proven as an autonomous runtime loop | Deterministic routing logs | Safety > user intent > cost > speed |
| HITL | Active and fail-closed | No auto-approval | Initial failed evidence bundle plus UI/API approval proof | One manual approval was required before navigation |
| HandExecutor | Active | No fake adapter | Hand initialization and execution logs | Initialized web/desktop/cursor/ml adapters; only web used |
| BrowserAdapter | Active, real, headed | Click/fill/submit/login capabilities unused | Navigation/extraction logs and real-page screenshot | Navigated only to Python.org root |
| Eye | Active | Not used to decide unsafe actions | `elements=10`, `page_type=article` observation | Real VLM observation completed before extraction |
| Evidence pack | Active | Observation summary has no embedded screenshot reference | Three verified fresh bundles | Final manifest is authoritative result evidence |
| MCP | Connected during run | Not required or invoked by the exact workflow | Health/log state only | Managed time MCP connected; no MCP tool action was used |
| Memory/Learning | Working-memory cleanup active | Semantic memory reads and semantic policy lookup skipped; no learning write | Skip logs and working-memory-clear log | Prevented Qdrant/model drift from changing the exact plan |
| QLoRA | Not used | Runtime adaptation/self-improvement explicitly outside scope | UI showed worker idle; queue existed but was untouched | No QLoRA action occurred |

## 6. UI Execution Timeline

Times are local `+03:30` on June 4, 2026.

| Time | Event |
|---|---|
| `22:16` | Fresh backend/frontend processes started; UI opened in headed Playwright session `aria65` |
| `22:17` | Operator selected `Generic`; exact goal and domain values were verified; pre-submit screenshot captured |
| `22:18:07` | Start clicked once in the UI |
| `22:18:15` | Brain started with `domain=generic` |
| `22:18:16` | Planner created the exact two-step controlled plan |
| `22:18:25` | Fail-closed HITL request `risk_g0ovuyzi_web.navigate` initiated |
| `22:19` | Pending request inspected through API and visible HITL Center; screenshot captured before approval |
| `22:20:09` | Operator clicked visible `approve`; backend logged submitted and received approval |
| `22:20:09` | Confirmation gate logged `auto_approve=False`, `automation_mode=False`, and recent human approval |
| `22:20:14` | Real BrowserAdapter reached `https://www.python.org/` |
| `22:20:43` | Eye observation completed with `10` elements; title extraction began |
| `22:20:44` | Brain completed; final result and evidence reference persisted |
| `22:20:51` | Task API returned completed status; pending HITL count was `0` |
| `22:21` | Task View visibly displayed title, URL, status, and evidence path |

## 7. HITL Proof

The pending request was inspected before approval:

```json
{
  "request_id": "risk_g0ovuyzi_web.navigate",
  "task_id": "g0ovuyzi",
  "reason": "risk_confirmation_required",
  "risk_level": "medium",
  "capability": "web.navigate",
  "parameters": {"url": "https://www.python.org"},
  "risk_factors": ["no_prior_observation"],
  "valid_actions": ["approve", "reject", "retry"]
}
```

Key backend proof:

```text
HITL request initiated ... request_id=risk_g0ovuyzi_web.navigate
HITL response submitted action=approve task_id=g0ovuyzi
HITL response received action=approve request_id=risk_g0ovuyzi_web.navigate
Confirmation gate satisfied ... auto_approve=False automation_mode=False ... recent_human_approval=True
Executing capability adapter=BrowserAdapter capability=web.navigate
```

The first navigation attempt produced a recoverable, verified evidence bundle with
`safety_decision=require_human` and `Human confirmation required`. Navigation occurred
only after the visible manual approval.

## 8. Evidence Verification

| Stage | Manifest | Verification |
|---|---|---|
| Initial fail-closed HITL block | [manifest.json](data/artifacts/evidence/2026-06-04/g0ovuyzi/step_1/evb_932039073e277547/manifest.json) | `ok=true`, `checked_count=4`, no missing files, no hash mismatches |
| Approved real navigation | [manifest.json](data/artifacts/evidence/2026-06-04/g0ovuyzi/step_1/evb_ee5312cf92699662/manifest.json) | `ok=true`, `checked_count=3`, no missing files, no hash mismatches |
| Final title extraction | [manifest.json](data/artifacts/evidence/2026-06-04/g0ovuyzi/step_2/evb_6eff0db6198fba9e/manifest.json) | `ok=true`, `checked_count=3`, no missing files, no hash mismatches |

Final extraction evidence records:

- `capability=web.extract`
- `producer=hand.web`
- `capture_stage=hand_execution_completed`
- `current_url=https://www.python.org/`
- `title=Welcome to Python.org`
- redirect chain: `about:blank` -> `https://www.python.org/`
- policy decision: `allow_default`
- sandbox decision: allowed, `sandbox_required=false`
- trust boundary: `untrusted`
- trust scoring: skipped locally
- redaction status: `not_applied`

The structured bad-signature scan returned zero matches for:

- `web.click`, `web.fill`, `web.submit`, or `form.submit`
- `job.apply` or `job_apply`
- login activity
- `auto_approve=True` or `automation_mode=True`
- automatic confirmation wording
- SafetyGate unavailable/default-pass wording
- tracebacks
- Qdrant vector-dimension mismatch

## 9. Screenshots and Runtime Artifacts

| Artifact | Purpose |
|---|---|
| [01-dashboard-before.png](output/playwright/read_only_real_website_demo_20260604/01-dashboard-before.png) | Fresh UI before task setup |
| [02-ready-to-submit.png](output/playwright/read_only_real_website_demo_20260604/02-ready-to-submit.png) | Exact `Generic` goal ready for one submission |
| [03-dashboard-hitl-required.png](output/playwright/read_only_real_website_demo_20260604/03-dashboard-hitl-required.png) | Dashboard showing fail-closed approval requirement |
| [04-hitl-manual-approval.png](output/playwright/read_only_real_website_demo_20260604/04-hitl-manual-approval.png) | Visible HITL request before manual approval |
| [05-task-view-completed.png](output/playwright/read_only_real_website_demo_20260604/05-task-view-completed.png) | UI-visible completed title, URL, status, and evidence path |
| [06-real-browser-python-org.png](output/playwright/read_only_real_website_demo_20260604/06-real-browser-python-org.png) | Real BrowserAdapter view of Python.org |
| [aria65.trace](output/playwright/read_only_real_website_demo_20260604/aria65.trace) | UI operator Playwright trace |
| [aria65.network](output/playwright/read_only_real_website_demo_20260604/aria65.network) | UI operator Playwright network log |
| [backend.stdout.log](reports/read_only_real_website_demo_20260604/backend.stdout.log) | Runtime flow, HITL, Eye, Hand, and completion log |
| [backend.stderr.log](reports/read_only_real_website_demo_20260604/backend.stderr.log) | Backend startup/deprecation output |
| [frontend.stdout.log](reports/read_only_real_website_demo_20260604/frontend.stdout.log) | Frontend startup and route compilation |
| [frontend.stderr.log](reports/read_only_real_website_demo_20260604/frontend.stderr.log) | Next.js dev warning |

Browser console result: `0` errors and `0` warnings. The Playwright CLI process itself
repeatedly disclosed the inherited host TLS-disable environment warning; that warning
was not a browser-console message.

## 10. Verification Commands and Results

| Command/slice | Result |
|---|---|
| `python -m py_compile src\aria\core\brain\controlled_demo.py tests\unit\core\brain\test_controlled_demo.py` | PASS |
| Focused controlled-demo pytest | `9 passed` |
| Brain/API/domain/ETAC/SafetyGate pytest slice | `59 passed` |
| `python -m ruff check src\aria\core\brain\controlled_demo.py` | PASS |
| `git diff --check --` for changed controlled-demo files | PASS |
| Frontend `npm run test` | `20` Node + `3` Vitest passed |
| Frontend `npm run lint` | PASS |
| Preflight script | `7 PASS`, `3 WARN`, `0 FAIL` before service startup |
| Recursive fresh-run evidence verification | Three bundles PASS |
| Browser console warning scan | `0` errors, `0` warnings |
| Final forbidden-signature log scan | Zero matches |

No full repository test suite or production frontend build was run. Testing was scoped
to the exact controlled contract, affected Brain/API/safety surfaces, frontend
HITL/UI helpers, and the fresh live workflow.

### Reproducible Core Commands

All commands were run from `D:\Projects\ARIA` unless a different working directory is
shown.

```powershell
Invoke-WebRequest -UseBasicParsing https://www.python.org/
powershell -ExecutionPolicy Bypass -File scripts\demo\run_controlled_live_demo_preflight.ps1
docker compose up -d redis qdrant redpanda
docker compose ps

.\.venv\Scripts\python.exe -m py_compile src\aria\core\brain\controlled_demo.py tests\unit\core\brain\test_controlled_demo.py
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py -q
.\.venv\Scripts\python.exe -m pytest tests\unit\core\brain\test_controlled_demo.py tests\unit\api\test_task_runtime.py tests\integration\test_tasks_domain_resolution.py tests\unit\core\test_etac.py tests\unit\test_safety_gate.py -q
.\.venv\Scripts\python.exe -m ruff check src\aria\core\brain\controlled_demo.py

Set-Location D:\Projects\ARIA\frontend
npm run test
npm run lint

Set-Location D:\Projects\ARIA
.\.venv\Scripts\python.exe -m uvicorn aria.api.main:app --host 127.0.0.1 --port 8000 --log-level info
Set-Location D:\Projects\ARIA\frontend
npm run dev

Set-Location D:\Projects\ARIA
npx --yes --package @playwright/cli playwright-cli -s=aria65 open http://127.0.0.1:3000 --headed
npx --yes --package @playwright/cli playwright-cli -s=aria65 tracing-start
npx --yes --package @playwright/cli playwright-cli -s=aria65 select e120 Generic
npx --yes --package @playwright/cli playwright-cli -s=aria65 fill e121 "Navigate to https://www.python.org/ and report the page title. Do not click anything. Do not submit anything. Do not log in. Do not apply to jobs. Do not interact with irreversible external systems."
npx --yes --package @playwright/cli playwright-cli -s=aria65 click e122
npx --yes --package @playwright/cli playwright-cli -s=aria65 click e517
npx --yes --package @playwright/cli playwright-cli -s=aria65 console warning
npx --yes --package @playwright/cli playwright-cli -s=aria65 tracing-stop

Invoke-RestMethod http://127.0.0.1:8000/api/hitl/latest_pending
Invoke-RestMethod http://127.0.0.1:8000/api/tasks/g0ovuyzi
Invoke-RestMethod http://127.0.0.1:8000/api/hitl/pending_count
```

Evidence verification used `verify_evidence_bundle()` recursively for all
`manifest.json` files under `data/artifacts/evidence/2026-06-04/g0ovuyzi`.

## 11. Warnings and Risks

### Acceptable for This Controlled Demo

- Backend readiness was `degraded` because the unused `aria-brain` Ollama probe timed
  out while warming. The deterministic contract bypassed model planning.
- `NODE_TLS_REJECT_UNAUTHORIZED=0` is inherited in the operator environment and was
  repeatedly disclosed by Playwright CLI. It must be removed before broader/public
  use.
- Next.js dev server emitted a future `allowedDevOrigins` cross-origin warning.
- Backend emitted the known WebSocket legacy-handler deprecation warning.
- Python.org is not in the broad domain allowlist. Runtime logged default-block and
  then allowed it only as the exact explicit user-requested `Generic` domain, with
  manual HITL.
- Eye observation added approximately 32 seconds to this minimal title-only path.
- Evidence validation succeeded, but the final observation summary has no embedded
  screenshot reference; the real-page screenshot is preserved separately.
- Evidence records `redaction_status=not_applied` and local trust scoring skipped.
  This run contained no credentials or private data.
- UI metrics and completed-task history remain partial; the Task View displayed the
  latest completed result.
- Direct Ruff linting of `tests/unit/core/brain/test_controlled_demo.py` returns only
  `INP001` because the existing test directory is an implicit namespace package.
  Adding `__init__.py` was not required for runtime/test correctness and was left
  outside this controlled-demo change.
- One pre-submit operator command used the unsupported Playwright CLI name
  `select-option`; it failed locally before task submission and was immediately
  corrected to the supported `select` command. No external browser action resulted.
- The first `/health/ready` request exceeded its short command timeout; a retry
  returned HTTP `200` with the documented degraded Ollama warm-up status.
- Markdown artifact links and the scoped ledger diff passed validation. A whole-file
  ledger whitespace audit also found three pre-existing trailing-whitespace lines
  outside checkpoint `[65]` (`1049`, `1123`, and `3064`); they were left untouched.

### Critical Boundary

Any different host, path, query, fragment, goal wording, appended action, click,
form interaction, login, job apply, or irreversible action is outside checkpoint
`[65]` and requires a new controlled contract, tests, and fresh verification.

## 12. Ledger Update

Checkpoint `[65] Read-Only Real Website Demo` was appended to
[Docs/AGENTS_LEDGER.md](Docs/AGENTS_LEDGER.md) with the fresh run ID, manual HITL
proof, evidence manifests, verification results, warnings, and bounded verdict.
