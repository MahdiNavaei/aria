# Master Execution Context

Generated: 2026-02-20

## 1) Context loading evidence

- Recursively read `D:\Projects\WorkFinder\Docs\Persian` text corpus.
- Read inventory: `Docs/Persian/QA/report/_docs-persian-read-inventory.csv`.
- Read root report corpus (`reports/**` + root report markdown/text/json/log artifacts).
- Read summary: `Docs/Persian/QA/report/_root-reports-read-summary.txt`.
- Binary assets under `Docs/Persian` are images (`.png`) and were indexed as binary artifacts.

Ingestion totals:
- `Docs/Persian` files: `174` total (`169` text + `5` binary images).
- Root report artifacts read: `515` text files (empty files handled explicitly).

`docs/persian/QA/report` historical state:
- No prior `docs/persian/QA/report` tree existed at start.
- New report directory initialized at `Docs/Persian/QA/report`.

## 2) System architecture baseline

Primary architecture references:
- `Docs/Persian/architecture.md`
- `Docs/Persian/event-model.md`
- `Docs/Persian/data-infrastructure.md`
- `Docs/Persian/contracts-and-schemas.md`
- `Docs/Persian/safety-and-guardrails.md`
- `Docs/Persian/replay-and-regression.md`
- `Docs/Persian/artifact-store.md`

Runtime implementation anchors:
- `src/aria/api/main.py`
- `src/aria/core/brain/graph.py`
- `src/aria/api/websocket/server.py`
- `src/aria/adapters/kafka/event_bus.py`
- `src/aria/adapters/redis/state_store.py`
- `src/aria/core/mcp/client.py`
- `src/aria/core/artifacts/store.py`

## 3) Graph lifecycle model

State core:
- State type: `AgentState` in `src/aria/core/brain/state.py`.
- Task statuses: `pending`, `planning`, `executing`, `waiting_human`, `completed`, `failed`, `cancelled`.

Graph topology:
- Graph file: `src/aria/core/brain/graph.py`.
- Nodes: `planner -> observer -> reasoner -> executor -> hitl` with conditional routing.
- Route guards: `_guarded_should_continue` and `_guarded_after_reasoner` normalize/fallback invalid routes.

Lifecycle invariants currently enforced:
- Terminal states map to `end`.
- HITL gate blocks progression when `waiting_human` (unless automation mode).
- Completion postcondition check downgrades invalid completion to `failed` if required artifacts are missing.
- Respond-only path still emits `SESSION_ENDED` with `last_response`.
- Preflight enforces Redis/Kafka/Qdrant readiness before execution.

## 4) WebSocket contract baseline

Server:
- `src/aria/api/websocket/server.py` mounted at `/ws`.
- Endpoints: `/`, `/ws`, `/session/{session_id}`.

Client->server command envelope compatibility:
- Supports both `{"type":"command","command":"start","payload":...}` and `{"type":"command","data":...}`.
- Supported commands: `start`, `stop`, `pause`, `resume`.

Server->client lifecycle contract:
- Emits `connected`, `status`, `step`, `event`, `screenshot`, `error`, `ping`.
- Lifecycle reducer `_reduce_lifecycle_snapshot` enforces deterministic transition semantics and rejects invalid terminal ordering.
- Message size protection via `_prepare_ws_message` truncation (`ws_message_too_large`).

Reconnect behavior:
- Session snapshot restore supported via `_session_status_message`.
- Heartbeat with ping/pong and timeout disconnect.

## 5) HITL enforcement model

Core components:
- Node: `src/aria/core/brain/nodes/hitl.py`.
- Timeout worker: `src/aria/hitl/timeout_worker.py`.
- API: `src/aria/api/routes/hitl.py`.

Flow:
- HITL request persisted to Redis key `hitl:{session_id}` with `expires_at`.
- Pending index managed via `hitl_pending_add/remove`.
- Responses update state to `responded`; timeout marks `expired`.
- Timeout worker emits `HITL_EXPIRED` and forced `SESSION_ENDED(status=failed,error_code=hitl_timeout)`.

Risk controls:
- Auto-expire path exists independent of UI responsiveness.
- Pending count and latest pending are API-observable.

## 6) Teacher/Judge logic model

Pipeline:
- Main mini-pipeline: `src/aria/core/teacher_judge/pipeline.py`.
- Learning gate: `src/aria/core/teacher_judge/learning.py`.
- Redaction: `src/aria/core/teacher_judge/redaction.py`.
- Contracts/idempotency: `src/aria/core/teacher_judge/kafka_contracts.py`.

Safety properties:
- Teacher critique -> Judge verdict gate before policy/memory/eval artifact apply.
- Judge reject blocks learning artifacts.
- Event key deterministic idempotency drop for duplicates.
- Schema-version compatibility guard.
- Outbound redaction strips secret-like values, raw HTML/text, and PII patterns.

## 7) Kafka event model

Adapter:
- `src/aria/adapters/kafka/event_bus.py`.

Observed guarantees:
- Event type to topic mapping in `_EVENT_TYPE_TOPIC`.
- Producer retry with bounded backoff.
- Event key idempotency cache window (`_idempotency_window_seconds = 3600`).
- Singleton bus with reconnect and infra auto-start fallback attempt.

Main lifecycle topics consumed by WS:
- `aria.brain.events`
- `aria.hand.events`
- `aria.eye.events`
- `aria.session.events`
- `aria.hitl.events`

## 8) Redis persistence model

Adapter:
- `src/aria/adapters/redis/state_store.py`.

Persistence semantics:
- Session state, working memory list, cache, flags, locks, HITL pending set.
- Configured TTLs and prefixes.
- Redis errors handled with retry and circuit breaker integration.
- Auto-start retry path for Redis infra.
- In-memory fallback exists when Redis remains unavailable.

Risk note:
- In-memory fallback preserves runtime continuity but weakens strict persistence guarantees across restarts.

## 9) MCP execution model

Client:
- `src/aria/core/mcp/client.py`.

Behavior:
- Endpoint resolution (`stdio` or `http`) with typed failure codes.
- Health snapshot includes `status`, `last_error_code`, `retry_hint`, command hints.
- Domain gate in WS: desktop tasks require MCP health pass.
- Tool invocation has per-class timeout budgets and typed tool errors.
- Optional ETAC validation hook before tool calls.

## 10) Artifact pipeline model

Store:
- `src/aria/core/artifacts/store.py`.

Pipeline semantics:
- Content-addressed SHA-256 naming.
- Metadata index with status lifecycle (`learned -> validated -> stable`).
- Integrity check via stored hash.
- Usage counters and auto-promotion heuristics.

Related trace artifacts:
- `src/aria/core/artifacts/schemas/trace.py`
- `src/aria/core/artifacts/schemas/trace_store.py`

## 11) Security and policy baseline

Primary modules:
- `src/aria/core/security/*`
- `src/aria/core/safety/domain_policy.py`
- `src/aria/core/trust/rbac/policy.py`
- `src/aria/core/teacher_judge/redaction.py`

Current controls evidenced by code/tests:
- JWT issue/verify and tamper rejection.
- Permission preflight tiers and scope checks (web/filesystem).
- High-impact confirmation gating.
- Rollback manager for failed write/unexpected outputs.
- Prompt-injection detector.
- Teacher/Judge outbound redaction for secrets/raw payloads.

## 12) Known historical bugs and regressions (from prior reports)

Derived from:
- `Docs/Persian/phases/reports/phase-02-report.md`
- `Docs/Persian/phases/reports/phase-03-report.md`
- `Docs/Persian/phases/reports/phase-04-report.md`
- `Docs/Persian/phases/reports/phase-05-report.md`
- `Docs/Persian/phases/reports/phase-13-report.md`
- `Docs/Persian/phases/reports/phase-35-report.md`
- `reports/audit/production_readiness_2026-02-11.md`

Historical issues to regression-watch:
- Mem0 response-shape mismatch causing empty experience IDs.
- HITL bridge syntax/flow issues.
- WebSocket enum/event mismatches and timestamp field misuse.
- Kafka health omission from readiness probe (later fixed in prior phase report).
- Resource cleanup leaks around event bus/websocket lifecycle.
- Extraction misclassification bugs in Digikala pricing scenario.
- Job extractor malformed payload coercion failures (`company=None` class of issues).
- Planner markdown-fence parsing brittleness.

## 13) Determinism and hard-stop watchlist for this QA run

Hard-stop triggers (must halt if detected):
- Determinism break (lifecycle/event order instability).
- Silent failure or false-positive completion.
- HITL bypass.
- Kafka message loss pattern.
- Redis state corruption or cross-session contamination.
- Teacher auto-patch without judge acceptance.

Execution policy for fixes:
- Root-cause only, minimal patches.
- No state machine rewrite.
- No event-name or payload contract mutation.
- No test disabling.
- Maximum 3 fix iterations per issue before blocking report.

## 14) Phase execution order lock

Locked sequence:
1. `01_Infrastructure_and_Determinism_Audit_STRICT.md`
2. `02_State_Machine_and_Graph_Formal_Verification.md`
3. `03_WebSocket_Contract_and_Event_Integrity_STRICT.md`
4. `04_HITL_Safety_Timeout_and_UX_Clarity_STRICT.md`
5. `05_Playwright_Full_E2E_Automation_STRICT.md`
6. `06_Teacher_and_Judge_Reliability_Audit_STRICT.md`
7. `07_Security_and_Policy_Hardening_STRICT.md`
8. `08_Performance_Load_and_Stress_Testing_STRICT.md`
9. `09_Production_Readiness_Certification_STRICT.md`
10. `10_Autonomous_Scenario_Stress_Orchestration_ULTRA_STRICT.md`
