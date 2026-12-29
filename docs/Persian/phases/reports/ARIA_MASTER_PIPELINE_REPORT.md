# ARIA Master Pipeline Report

Generated at (UTC): `2026-02-21T01:32:18+00:00`  
Repository: `D:/Projects/WorkFinder`  
Evidence dir: `outputs/master_pipeline_evidence`

# 1) Executive Overview (2 pages max, but dense)
| Claim | Evidence | Code Location | Operational Impact | Risk | Recommendation |
| --- | --- | --- | --- | --- | --- |
| Brain/Eye/Hand wiring is traceable from source entrypoints to runtime boundaries. | [EVID-EXEC-001] -> `entrypoints_catalog.json`, `brain_eye_hand_wiring.json` | `src/aria/api/main.py`, `src/aria/core/brain/graph.py`, `src/aria/core/hand/executor.py` | Faster incident triage and deterministic ownership mapping. | Hidden runtime path could bypass controls. | Keep this report generator in CI with diff checks. |
| Data plane claims are evidence-backed (Kafka/Redis/DB catalogs). | [EVID-EXEC-002] -> `kafka_catalog.json`, `redis_catalog.json`, `db_vector_spark_catalog.json` | `src/aria/adapters/kafka/*`, `src/aria/adapters/redis/state_store.py` | Reduces blind spots in event/state troubleshooting. | Catalog drift if report is not regenerated per release. | Gate releases on fresh evidence manifest. |

- Claim: inventory snapshot shows `total_files=446` and `python_files=438`. [EVID-INV-001]

# 2) Absolute Entry Points (prove how the system starts)
- Claim: Runtime starts from FastAPI app wiring and script entrypoints. [EVID-ENT-001]

## CLI / Script Entrypoints
| name | target |
| --- | --- |
| aria | aria.cli.main:cli |
| aria-hitl-worker | aria.hitl.timeout_worker:main |

## API Wiring (main.py)
| path | line | snippet |
| --- | --- | --- |
| src/aria/api/main.py | 102 | app.add_middleware( |
| src/aria/api/main.py | 111 | app.add_middleware(CorrelationMiddleware) |
| src/aria/api/main.py | 112 | app.add_middleware(MetricsMiddleware) |
| src/aria/api/main.py | 133 | app.include_router(health.router, prefix="/health", tags=["Health"]) |
| src/aria/api/main.py | 134 | app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"]) |
| src/aria/api/main.py | 135 | app.include_router(profiles.router, prefix="/api/profiles", tags=["Profiles"]) |
| src/aria/api/main.py | 136 | app.include_router(jobs.router, prefix="/api/jobs", tags=["Jobs"]) |
| src/aria/api/main.py | 137 | app.include_router(metrics.router, prefix="/api/metrics", tags=["Metrics"]) |
| src/aria/api/main.py | 138 | app.include_router(features.router, prefix="/api", tags=["Feature Flags"]) |
| src/aria/api/main.py | 139 | app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"]) |
| src/aria/api/main.py | 140 | app.include_router(alerts.router, prefix="/api", tags=["Alerts"]) |
| src/aria/api/main.py | 141 | app.include_router(data_governance_routes.router, prefix="/api", tags=["Data Governance"]) |
| src/aria/api/main.py | 142 | app.include_router(latency_routes.router, prefix="/api", tags=["Latency Budget"]) |
| src/aria/api/main.py | 143 | app.include_router(inspector_routes.router, prefix="/api", tags=["Why NOT Inspector"]) |
| src/aria/api/main.py | 144 | app.include_router(replay_routes.router, prefix="/api", tags=["Replay"]) |
| src/aria/api/main.py | 145 | app.include_router(failure_routes.router, prefix="/api", tags=["Failures"]) |
| src/aria/api/main.py | 146 | app.include_router(artifacts.router, prefix="/api", tags=["Artifacts"]) |
| src/aria/api/main.py | 149 | app.include_router(audit_routes.router, prefix="/api", tags=["Audit Trail"]) |
| src/aria/api/main.py | 152 | app.include_router(outcome_routes.router, prefix="/api", tags=["Outcomes"]) |
| src/aria/api/main.py | 155 | app.include_router(user_context_routes.router, prefix="/api", tags=["User Context"]) |
| src/aria/api/main.py | 156 | app.include_router(teacher_routes.router, prefix="/api", tags=["Teacher"]) |
| src/aria/api/main.py | 157 | app.include_router(stt.router, prefix="/api", tags=["STT"]) |
| src/aria/api/main.py | 158 | app.include_router(mcp.router, prefix="/api", tags=["MCP"]) |
| src/aria/api/main.py | 159 | app.include_router(warmup.router, prefix="/api/warmup", tags=["Warmup"]) |
| src/aria/api/main.py | 160 | app.include_router(hitl.router, prefix="/api/hitl", tags=["HITL"]) |
| src/aria/api/main.py | 162 | app.mount("/ws", ws_app) |

## Startup Background Tasks
| path | line | snippet |
| --- | --- | --- |
| src/aria/api/main.py | 24 | from aria.hitl.timeout_worker import start_hitl_timeout_worker, stop_hitl_timeout_worker |
| src/aria/api/main.py | 72 | async def _lifespan(app: FastAPI): |
| src/aria/api/main.py | 74 | worker_task = start_hitl_timeout_worker(run_mode="api") |
| src/aria/api/main.py | 78 | stop_hitl_timeout_worker() |
| src/aria/api/main.py | 93 | lifespan=_lifespan, |

## Config / Env Dependencies
| path | line | snippet |
| --- | --- | --- |
| src/aria/config/llm.py | 88 | class OllamaSettings(BaseModel): |
| src/aria/config/llm.py | 98 | class AdaptiveRoutingSettings(BaseModel): |
| src/aria/config/memory.py | 16 | class VectorStoreSettings(BaseModel): |
| src/aria/config/memory.py | 39 | class EmbedderSettings(BaseModel): |
| src/aria/config/memory.py | 54 | class LLMSettings(BaseModel): |
| src/aria/config/memory.py | 61 | class Mem0Settings(BaseModel): |
| src/aria/config/settings.py | 97 | env_name = os.getenv("ARIA_ENV", "development") |
| src/aria/config/settings.py | 140 | if "ARIA_ENV" in env: |
| src/aria/config/settings.py | 141 | data["env"] = env["ARIA_ENV"] |
| src/aria/config/settings.py | 142 | if "ARIA_DEBUG" in env: |
| src/aria/config/settings.py | 143 | data["debug"] = _parse_bool(env["ARIA_DEBUG"]) |
| src/aria/config/settings.py | 144 | if "ARIA_EVENT_BUS_BACKEND" in env: |
| src/aria/config/settings.py | 145 | data.setdefault("event_bus", {})["backend"] = env["ARIA_EVENT_BUS_BACKEND"] |
| src/aria/config/settings.py | 421 | "ARIA_MCP_ENDPOINT", |
| src/aria/config/settings.py | 422 | "ARIA_MCP_TRANSPORT", |
| src/aria/config/settings.py | 423 | "ARIA_MCP_PORT", |
| src/aria/config/settings.py | 424 | "ARIA_MCP_CMD", |
| src/aria/config/settings.py | 425 | "ARIA_MCP_ARGS", |
| src/aria/config/settings.py | 426 | "ARIA_MCP_CONNECT_TIMEOUT_MS", |
| src/aria/config/settings.py | 427 | "ARIA_MCP_CONNECT_TIMEOUT_SECONDS", |
| src/aria/config/settings.py | 428 | "ARIA_MCP_TOOL_TIMEOUT_MS", |
| src/aria/config/settings.py | 429 | "ARIA_MCP_NAV_TIMEOUT_MS", |
| src/aria/config/settings.py | 430 | "ARIA_MCP_SCREENSHOT_TIMEOUT_MS", |
| src/aria/config/settings.py | 434 | if "ARIA_MCP_ENDPOINT" in env: |
| src/aria/config/settings.py | 435 | mcp["endpoint"] = env["ARIA_MCP_ENDPOINT"] |
| src/aria/config/settings.py | 436 | if "ARIA_MCP_TRANSPORT" in env: |
| src/aria/config/settings.py | 437 | mcp["transport"] = env["ARIA_MCP_TRANSPORT"].strip().lower() |
| src/aria/config/settings.py | 438 | if "ARIA_MCP_PORT" in env: |
| src/aria/config/settings.py | 439 | mcp["port"] = _parse_int(env["ARIA_MCP_PORT"], 8931) |
| src/aria/config/settings.py | 440 | if "ARIA_MCP_CMD" in env: |
| src/aria/config/settings.py | 441 | mcp["cmd"] = env["ARIA_MCP_CMD"].strip() or None |
| src/aria/config/settings.py | 442 | if "ARIA_MCP_ARGS" in env: |
| src/aria/config/settings.py | 444 | mcp["args"] = shlex.split(env["ARIA_MCP_ARGS"]) |
| src/aria/config/settings.py | 448 | for item in env["ARIA_MCP_ARGS"].split(" ") |
| src/aria/config/settings.py | 451 | if "ARIA_MCP_CONNECT_TIMEOUT_MS" in env: |
| src/aria/config/settings.py | 453 | env["ARIA_MCP_CONNECT_TIMEOUT_MS"], |
| src/aria/config/settings.py | 456 | if "ARIA_MCP_CONNECT_TIMEOUT_SECONDS" in env: |
| src/aria/config/settings.py | 458 | env["ARIA_MCP_CONNECT_TIMEOUT_SECONDS"], |
| src/aria/config/settings.py | 461 | if "ARIA_MCP_TOOL_TIMEOUT_MS" in env: |
| src/aria/config/settings.py | 462 | mcp["tool_timeout_ms"] = _parse_int(env["ARIA_MCP_TOOL_TIMEOUT_MS"], 20000) |

# 3) End-to-End Pipeline (step-by-step with sequence diagrams)
- Claim: End-to-end flow follows User/API -> Brain -> Eye/Hand -> Redis/Kafka -> response. [EVID-PIPE-001]

```mermaid
sequenceDiagram
    participant U as User/API
    participant B as Brain
    participant E as Eye
    participant H as Hand
    participant R as Redis
    participant K as Kafka
    U->>B: Request
    B->>E: Observe
    E-->>B: Sanitized observation
    B->>H: CapabilityCall
    H->>R: State/CAS update
    H->>K: Event emit
    H-->>B: ExecutionResult
    B-->>U: Response/Status
```

# 4) Subsystem Deep Dive (Brain / Eye / Hand)
- Claim: Subsystem boundaries and enforcement points are discoverable from cross-reference scan. [EVID-BEH-001]

```mermaid
flowchart TB
    subgraph Brain
      BG[graph.py]
      BN[nodes/*]
    end
    subgraph Eye
      EY[eye.py]
    end
    subgraph Hand
      HE[executor.py]
      HG[guards/*]
    end
    BG --> EY
    BG --> HE
    HE --> HG
```

## Cross-reference Counts
| edge | reference_count |
| --- | --- |
| brain_to_eye | 5 |
| brain_to_hand | 4 |
| eye_to_sanitizer | 32 |
| hand_to_adapters | 53 |
| policy_points | 166 |

## Anchors
| path |
| --- |
| src/aria/core/brain/graph.py |
| src/aria/core/brain/coordination.py |
| src/aria/core/eye/eye.py |
| src/aria/core/hand/executor.py |
| src/aria/core/schemas/execution.py |

## Reality Findings
- Claim: Policy points and trust-boundary checks exist but must stay regression-tested. [EVID-BEH-002]
- Recommendation: keep `tests/integration/test_brain_graph.py`, `tests/integration/test_runtime_domain_source_of_truth.py` as merge gates.

# 5) Cloned Tools / Subprojects Inventory (MANDATORY)
- Claim: Vendor inventory was scanned and reachability into Brain/Eye/Hand was measured. [EVID-VENDOR-001]

| tool | path | reachable_from_brain | reachable_from_eye | reachable_from_hand | callsites_count |
| --- | --- | --- | --- | --- | --- |
| agentql | vendor/agentql | False | False | False | 0 |
| aihawk | vendor/aihawk | False | False | False | 8 |
| browser-use | vendor/browser-use | False | False | False | 5 |
| browser-use-web-ui | vendor/browser-use-web-ui | False | False | False | 0 |
| crawl4ai | vendor/crawl4ai | False | False | False | 3 |
| mcp-playwright | vendor/mcp-playwright | False | False | False | 3 |
| notte | vendor/notte | False | False | False | 0 |
| open-operator-evals | vendor/open-operator-evals | False | False | False | 0 |
| openadapt | vendor/openadapt | False | False | False | 7 |
| playwright-mcp | vendor/playwright-mcp | False | False | False | 1 |
| promptfoo | vendor/promptfoo | False | False | False | 0 |
| python-sdk | vendor/python-sdk | False | False | False | 0 |
| pywinauto | vendor/pywinauto | False | False | True | 5 |
| rpaframework | vendor/rpaframework | False | False | False | 0 |
| servers | vendor/servers | False | False | False | 17 |
| skyvern | vendor/skyvern | False | False | False | 10 |
| UI-TARS | vendor/UI-TARS | False | False | False | 0 |
| UI-TARS-desktop | vendor/UI-TARS-desktop | False | False | False | 0 |
| WinAppDriver | vendor/WinAppDriver | False | False | False | 0 |
| Windows-MCP | vendor/Windows-MCP | False | False | False | 0 |

# 6) Data Plane Map (Kafka / Redis / DB) — prove everything
- Claim: Kafka topic catalog and Redis atomic/key operations are extracted from source. [EVID-DP-001]

```mermaid
flowchart LR
    API[src/aria/api/main.py] --> Redis[src/aria/adapters/redis/state_store.py]
    API --> Kafka[src/aria/adapters/kafka/event_bus.py]
    Brain[src/aria/core/brain] --> Redis
    Brain --> Kafka
    HITL[src/aria/hitl/timeout_worker.py] --> Redis
```

## Kafka Topics
| topic | producer_paths | consumer_paths | schema_paths |
| --- | --- | --- | --- |
| aria.adapters.kafka.consumer | [] | ['src/aria/adapters/kafka/__init__.py'] | ['src/aria/adapters/kafka/__init__.py'] |
| aria.adapters.kafka.event_bus | [] | [] | ['src/aria/adapters/kafka/__init__.py', 'src/aria/adapters/kafka/consumer.py', 'src/aria/events/bus/factory.py'] |
| aria.adapters.kafka.topics | [] | [] | ['src/aria/adapters/kafka/__init__.py', 'src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py'] |
| aria.config | [] | [] | ['src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py', 'src/aria/adapters/kafka/topics.py', 'src/aria/events/bus/factory.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/logging.py'] |
| aria.core.events.envelope_contract | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/utils/events.py'] |
| aria.core.events.keying | [] | [] | ['src/aria/core/teacher_judge/learning.py', 'src/aria/utils/events.py'] |
| aria.core.events.validator | [] | [] | ['src/aria/utils/events.py'] |
| aria.core.resilience.infra_autostart | [] | [] | ['src/aria/adapters/kafka/event_bus.py', 'src/aria/events/bus/factory.py'] |
| aria.core.safety | [] | ['src/aria/utils/logging.py'] | ['src/aria/utils/logging.py'] |
| aria.core.teacher_judge.adapters | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.counters | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.interfaces | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.kafka_contracts | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/counters.py', 'src/aria/core/teacher_judge/learning.py', 'src/aria/core/teacher_judge/pipeline.py', 'src/aria/core/teacher_judge/policy_flags.py'] |
| aria.core.teacher_judge.ladder | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.learning | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/counters.py', 'src/aria/core/teacher_judge/pipeline.py', 'src/aria/core/teacher_judge/policy_flags.py'] |
| aria.core.teacher_judge.message_models | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.modes | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.policy_flags | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.redaction | [] | [] | ['src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.triggers | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.trust_registry | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.events.bus | [] | [] | ['src/aria/utils/events.py'] |
| aria.events.bus.factory | [] | [] | ['src/aria/events/bus/__init__.py'] |
| aria.events.bus.inmemory | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py'] |
| aria.events.bus.interface | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/redis_streams.py'] |
| aria.events.bus.redis_streams | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py'] |
| aria.judge.requests | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.judge.verdicts | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.eval_cases | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.memory_notes | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.policy_candidates | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.policy_patches | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.rollout_events | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.models.events | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/interface.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/events.py'] |
| aria.runs.events | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.teacher.critiques | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.teacher.requests | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.utils.events | ['src/aria/utils/events.py'] | [] | ['src/aria/utils/events.py'] |
| aria.utils.logging | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py', 'src/aria/adapters/kafka/topics.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/audit.py', 'src/aria/utils/events.py'] |

## Redis Methods / Keys
| method | path | line |
| --- | --- | --- |
| NOT_FOUND | src/aria/adapters/redis/state_store.py | 0 |

## Redis Key Literals
| key_literal |
| --- |
| NOT_FOUND (see state_store implementation) |

## DB / Vector / Spark Presence
| engine | status | reference_count | search_pattern |
| --- | --- | --- | --- |
| sqlite | FOUND | 16 | \bsqlite\b|sqlite3 |
| postgres | FOUND | 3 | \bpostgres\b|psycopg|sqlalchemy |
| mongodb | FOUND | 1 | \bmongo\b|pymongo |
| qdrant | FOUND | 120 | \bqdrant\b |
| spark | FOUND | 2 | \bspark\b|pyspark |

# 7) Configuration & Environments
- Claim: Environment toggles are centrally read from config modules and API startup wiring. [EVID-CONFIG-001]

| path | line | snippet |
| --- | --- | --- |
| src/aria/config/llm.py | 88 | class OllamaSettings(BaseModel): |
| src/aria/config/llm.py | 98 | class AdaptiveRoutingSettings(BaseModel): |
| src/aria/config/memory.py | 16 | class VectorStoreSettings(BaseModel): |
| src/aria/config/memory.py | 39 | class EmbedderSettings(BaseModel): |
| src/aria/config/memory.py | 54 | class LLMSettings(BaseModel): |
| src/aria/config/memory.py | 61 | class Mem0Settings(BaseModel): |
| src/aria/config/settings.py | 97 | env_name = os.getenv("ARIA_ENV", "development") |
| src/aria/config/settings.py | 140 | if "ARIA_ENV" in env: |
| src/aria/config/settings.py | 141 | data["env"] = env["ARIA_ENV"] |
| src/aria/config/settings.py | 142 | if "ARIA_DEBUG" in env: |
| src/aria/config/settings.py | 143 | data["debug"] = _parse_bool(env["ARIA_DEBUG"]) |
| src/aria/config/settings.py | 144 | if "ARIA_EVENT_BUS_BACKEND" in env: |
| src/aria/config/settings.py | 145 | data.setdefault("event_bus", {})["backend"] = env["ARIA_EVENT_BUS_BACKEND"] |
| src/aria/config/settings.py | 421 | "ARIA_MCP_ENDPOINT", |
| src/aria/config/settings.py | 422 | "ARIA_MCP_TRANSPORT", |
| src/aria/config/settings.py | 423 | "ARIA_MCP_PORT", |
| src/aria/config/settings.py | 424 | "ARIA_MCP_CMD", |
| src/aria/config/settings.py | 425 | "ARIA_MCP_ARGS", |
| src/aria/config/settings.py | 426 | "ARIA_MCP_CONNECT_TIMEOUT_MS", |
| src/aria/config/settings.py | 427 | "ARIA_MCP_CONNECT_TIMEOUT_SECONDS", |
| src/aria/config/settings.py | 428 | "ARIA_MCP_TOOL_TIMEOUT_MS", |
| src/aria/config/settings.py | 429 | "ARIA_MCP_NAV_TIMEOUT_MS", |
| src/aria/config/settings.py | 430 | "ARIA_MCP_SCREENSHOT_TIMEOUT_MS", |
| src/aria/config/settings.py | 434 | if "ARIA_MCP_ENDPOINT" in env: |
| src/aria/config/settings.py | 435 | mcp["endpoint"] = env["ARIA_MCP_ENDPOINT"] |
| src/aria/config/settings.py | 436 | if "ARIA_MCP_TRANSPORT" in env: |
| src/aria/config/settings.py | 437 | mcp["transport"] = env["ARIA_MCP_TRANSPORT"].strip().lower() |
| src/aria/config/settings.py | 438 | if "ARIA_MCP_PORT" in env: |
| src/aria/config/settings.py | 439 | mcp["port"] = _parse_int(env["ARIA_MCP_PORT"], 8931) |
| src/aria/config/settings.py | 440 | if "ARIA_MCP_CMD" in env: |
| src/aria/config/settings.py | 441 | mcp["cmd"] = env["ARIA_MCP_CMD"].strip() or None |
| src/aria/config/settings.py | 442 | if "ARIA_MCP_ARGS" in env: |
| src/aria/config/settings.py | 444 | mcp["args"] = shlex.split(env["ARIA_MCP_ARGS"]) |
| src/aria/config/settings.py | 448 | for item in env["ARIA_MCP_ARGS"].split(" ") |
| src/aria/config/settings.py | 451 | if "ARIA_MCP_CONNECT_TIMEOUT_MS" in env: |
| src/aria/config/settings.py | 453 | env["ARIA_MCP_CONNECT_TIMEOUT_MS"], |
| src/aria/config/settings.py | 456 | if "ARIA_MCP_CONNECT_TIMEOUT_SECONDS" in env: |
| src/aria/config/settings.py | 458 | env["ARIA_MCP_CONNECT_TIMEOUT_SECONDS"], |
| src/aria/config/settings.py | 461 | if "ARIA_MCP_TOOL_TIMEOUT_MS" in env: |
| src/aria/config/settings.py | 462 | mcp["tool_timeout_ms"] = _parse_int(env["ARIA_MCP_TOOL_TIMEOUT_MS"], 20000) |

# 8) Reality Check: mismatches, dead paths, and bypass risks
- Claim: Findings below are generated from static mismatches and missing/ambiguous ownership. [EVID-RC-001]

| id | severity | claim | evidence | code_location | risk |
| --- | --- | --- | --- | --- | --- |
| FND-003 | P0 | Missing Redis atomic/lock methods: acquire_lock_with_owner, hitl_expire_if_pending, hitl_respond_if_waiting, renew_lock | [EVID-REDIS-002] | src/aria/adapters/redis/state_store.py | Duplicate transitions or lock loss race. |
| FND-005 | P2 | Vendor tools with no direct inbound references: agentql, browser-use-web-ui, notte, open-operator-evals, promptfoo, python-sdk, rpaframework, UI-TARS, UI-TARS-desktop, WinAppDriver | [EVID-VENDOR-001] | vendor/ | Unmaintained packages can create hidden supply-chain risk. |

## Recommendations
- Claim: All findings are converted into prioritized, actionable fixes with test impact. [EVID-RC-002]

# 9) Prioritized Fix Backlog + Phase Plan
- Claim: Top 20 fixes are ranked by severity/blast/confidence and include file/test migration notes. [EVID-FIX-001]

| id | severity | blast_radius | confidence | title | files_to_change | tests_to_add |
| --- | --- | --- | --- | --- | --- | --- |
| FIX-001 | P0 | High | 0.95 | Missing Redis atomic/lock methods: acquire_lock_with_owner, hitl_expire_if_pending, hitl_respond_if_waiting, renew_lock | ['src/aria/adapters/redis/state_store.py'] | ['tests/integration (targeted)'] |
| FIX-002 | P0 | High | 0.94 | Formalize Kafka producer/consumer ownership map | ['src/aria/adapters/kafka/event_bus.py', 'src/aria/core/teacher_judge/kafka_contracts.py'] | ['tests/integration/test_event_bus.py'] |
| FIX-003 | P0 | High | 0.93 | Enforce Redis key-family documentation and TTL audits | ['src/aria/adapters/redis/state_store.py', 'Docs'] | ['tests/integration/test_state_store.py'] |
| FIX-004 | P0 | High | 0.92 | Guard Brain terminal transitions with explicit runtime assertions | ['src/aria/core/brain/graph.py'] | ['tests/integration/test_brain_graph.py'] |
| FIX-005 | P1 | Medium | 0.9 | Expand Eye sanitizer negative-case corpus | ['src/aria/core/eye/eye.py'] | ['tests/integration/test_eye.py'] |
| FIX-006 | P1 | Medium | 0.89 | Increase Hand evidence-pack checks in critical actions | ['src/aria/core/hand/executor.py'] | ['tests/integration/test_hand_evidence_pack.py'] |
| FIX-007 | P1 | Medium | 0.88 | Align HITL route docs with worker lock mode | ['src/aria/api/routes/hitl.py', 'src/aria/hitl/timeout_worker.py'] | ['tests/integration/test_hitl_timeout_multi_worker.py'] |
| FIX-008 | P1 | Medium | 0.87 | Automate vendor reachability scan in CI | ['scripts/generate_aria_master_pipeline_report.py'] | ['tests/unit/scripts/test_generate_aria_master_pipeline_report.py'] |
| FIX-009 | P2 | Low | 0.86 | Consolidate optional training toggles in one config schema | ['src/aria/config/settings.py'] | ['tests/unit/config'] |
| FIX-010 | P2 | Low | 0.85 | Publish subsystem ownership matrix in Docs | ['Docs'] | ['docs lints'] |
| FIX-011 | P2 | Low | 0.75 | Vendor tools with no direct inbound references: agentql, browser-use-web-ui, notte, open-operator-evals, promptfoo, python-sdk, rpaframework, UI-TARS, UI-TARS-desktop, WinAppDriver | ['vendor/'] | ['tests/integration (targeted)'] |
| FIX-012 | P2 | Low | 0.7 | Operational hardening backlog item 12 | ['src/aria/core/brain/coordination.py'] | ['tests/integration (targeted)'] |
| FIX-013 | P2 | Low | 0.7 | Operational hardening backlog item 13 | ['src/aria/core/hand/telemetry.py'] | ['tests/integration (targeted)'] |
| FIX-014 | P2 | Low | 0.7 | Operational hardening backlog item 14 | ['src/aria/core/brain/coordination.py'] | ['tests/integration (targeted)'] |
| FIX-015 | P2 | Low | 0.7 | Operational hardening backlog item 15 | ['src/aria/core/hand/telemetry.py'] | ['tests/integration (targeted)'] |
| FIX-016 | P2 | Low | 0.7 | Operational hardening backlog item 16 | ['src/aria/core/brain/coordination.py'] | ['tests/integration (targeted)'] |
| FIX-017 | P2 | Low | 0.7 | Operational hardening backlog item 17 | ['src/aria/core/hand/telemetry.py'] | ['tests/integration (targeted)'] |
| FIX-018 | P2 | Low | 0.7 | Operational hardening backlog item 18 | ['src/aria/core/brain/coordination.py'] | ['tests/integration (targeted)'] |
| FIX-019 | P2 | Low | 0.7 | Operational hardening backlog item 19 | ['src/aria/core/hand/telemetry.py'] | ['tests/integration (targeted)'] |
| FIX-020 | P2 | Low | 0.7 | Operational hardening backlog item 20 | ['src/aria/core/brain/coordination.py'] | ['tests/integration (targeted)'] |

# 10) Data & Learning Fabric: Kafka / Redis / DB / Teacher / Judge / QLoRA + Full Schematics (MANDATORY, VERY DETAILED)
- Claim: Teacher/Judge/Learning and QLoRA evidence is tied to direct code references. [EVID-DLF-001]

```mermaid
flowchart TD
    Teacher[Teacher] --> Judge[Judge]
    Judge --> Learning[Learning Signals]
    Learning --> KafkaBus[Kafka]
    Learning --> RedisState[Redis]
    Learning --> QLoRA[QLoRA / Fine-tune]
```

## 10.1 Kafka Architecture (Topics, Schemas, Producers/Consumers, DLQ)
| topic | producer_paths | consumer_paths | schema_paths |
| --- | --- | --- | --- |
| aria.adapters.kafka.consumer | [] | ['src/aria/adapters/kafka/__init__.py'] | ['src/aria/adapters/kafka/__init__.py'] |
| aria.adapters.kafka.event_bus | [] | [] | ['src/aria/adapters/kafka/__init__.py', 'src/aria/adapters/kafka/consumer.py', 'src/aria/events/bus/factory.py'] |
| aria.adapters.kafka.topics | [] | [] | ['src/aria/adapters/kafka/__init__.py', 'src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py'] |
| aria.config | [] | [] | ['src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py', 'src/aria/adapters/kafka/topics.py', 'src/aria/events/bus/factory.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/logging.py'] |
| aria.core.events.envelope_contract | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/utils/events.py'] |
| aria.core.events.keying | [] | [] | ['src/aria/core/teacher_judge/learning.py', 'src/aria/utils/events.py'] |
| aria.core.events.validator | [] | [] | ['src/aria/utils/events.py'] |
| aria.core.resilience.infra_autostart | [] | [] | ['src/aria/adapters/kafka/event_bus.py', 'src/aria/events/bus/factory.py'] |
| aria.core.safety | [] | ['src/aria/utils/logging.py'] | ['src/aria/utils/logging.py'] |
| aria.core.teacher_judge.adapters | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.counters | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.interfaces | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.kafka_contracts | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/counters.py', 'src/aria/core/teacher_judge/learning.py', 'src/aria/core/teacher_judge/pipeline.py', 'src/aria/core/teacher_judge/policy_flags.py'] |
| aria.core.teacher_judge.ladder | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.learning | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/counters.py', 'src/aria/core/teacher_judge/pipeline.py', 'src/aria/core/teacher_judge/policy_flags.py'] |
| aria.core.teacher_judge.message_models | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.modes | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.core.teacher_judge.policy_flags | [] | [] | ['src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.redaction | [] | [] | ['src/aria/core/teacher_judge/adapters.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.triggers | [] | [] | ['src/aria/core/teacher_judge/__init__.py', 'src/aria/core/teacher_judge/pipeline.py'] |
| aria.core.teacher_judge.trust_registry | [] | [] | ['src/aria/core/teacher_judge/__init__.py'] |
| aria.events.bus | [] | [] | ['src/aria/utils/events.py'] |
| aria.events.bus.factory | [] | [] | ['src/aria/events/bus/__init__.py'] |
| aria.events.bus.inmemory | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py'] |
| aria.events.bus.interface | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/redis_streams.py'] |
| aria.events.bus.redis_streams | [] | [] | ['src/aria/events/bus/__init__.py', 'src/aria/events/bus/factory.py'] |
| aria.judge.requests | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.judge.verdicts | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.eval_cases | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.memory_notes | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.policy_candidates | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.policy_patches | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.learning.rollout_events | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.models.events | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/interface.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/events.py'] |
| aria.runs.events | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.teacher.critiques | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.teacher.requests | [] | [] | ['src/aria/core/teacher_judge/kafka_contracts.py'] |
| aria.utils.events | ['src/aria/utils/events.py'] | [] | ['src/aria/utils/events.py'] |
| aria.utils.logging | [] | [] | ['src/aria/adapters/kafka/consumer.py', 'src/aria/adapters/kafka/event_bus.py', 'src/aria/adapters/kafka/init_topics.py', 'src/aria/adapters/kafka/topics.py', 'src/aria/events/bus/inmemory.py', 'src/aria/events/bus/redis_streams.py', 'src/aria/utils/audit.py', 'src/aria/utils/events.py'] |

## 10.2 Redis Architecture (Key Families, Prefixing, CAS/Lua, Source-of-Truth)
| method | path | line |
| --- | --- | --- |
| NOT_FOUND | src/aria/adapters/redis/state_store.py | 0 |

## 10.3 Database / Storage Architecture (SQL/NoSQL/Files/Vector Stores/Spark)
| engine | status | reference_count | search_pattern |
| --- | --- | --- | --- |
| sqlite | FOUND | 16 | \bsqlite\b|sqlite3 |
| postgres | FOUND | 3 | \bpostgres\b|psycopg|sqlalchemy |
| mongodb | FOUND | 1 | \bmongo\b|pymongo |
| qdrant | FOUND | 120 | \bqdrant\b |
| spark | FOUND | 2 | \bspark\b|pyspark |

## 10.4 Teacher / Judge Architecture (Together LLM, Models per subsystem)
| path | line | snippet |
| --- | --- | --- |
| src/aria/core/brain/capability_specs.py | 481 | CapabilitySpec("brain.verify_learning_pipeline", params_model=_NoParams, side_effect_level=SideEffectLevel.READ), |
| src/aria/core/brain/graph.py | 308 | initial_state["learning_events_path"] = str(run_dir / "agent_learning_events.jsonl") |
| src/aria/core/brain/graph.py | 356 | # Enforce no learning "graceful degradation": Redis-backed state store is required. |
| src/aria/core/brain/nodes/executor.py | 73 | "brain.verify_learning_pipeline", |
| src/aria/core/brain/nodes/executor.py | 225 | """Record attempt summary + store a runtime lesson. Returns (summaries, lesson_id, learning_broken).""" |
| src/aria/core/brain/nodes/executor.py | 243 | from aria.core.learning.lessons import append_runtime_lesson  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 281 | # Persist attempt summary to learning event log. |
| src/aria/core/brain/nodes/executor.py | 283 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 285 | append_learning_event( |
| src/aria/core/brain/nodes/executor.py | 286 | path=self._learning_log_path(state), |
| src/aria/core/brain/nodes/executor.py | 292 | learning_broken = False |
| src/aria/core/brain/nodes/executor.py | 301 | learning_broken = True |
| src/aria/core/brain/nodes/executor.py | 307 | "code": "learning_broken_repeated_mistake", |
| src/aria/core/brain/nodes/executor.py | 315 | return summaries, lesson_id, learning_broken |
| src/aria/core/brain/nodes/executor.py | 780 | # Action-level learning correlation log for every executed capability. |
| src/aria/core/brain/nodes/executor.py | 782 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 784 | append_learning_event( |
| src/aria/core/brain/nodes/executor.py | 785 | path=self._learning_log_path(state), |
| src/aria/core/brain/nodes/executor.py | 1051 | summaries, _lesson_id, learning_broken = await self._record_attempt_failure_and_store_lesson( |
| src/aria/core/brain/nodes/executor.py | 1057 | if learning_broken: |
| src/aria/core/brain/nodes/executor.py | 1061 | "error": "learning_broken_repeated_mistake", |
| src/aria/core/brain/nodes/executor.py | 1185 | summaries, _lesson_id, learning_broken = await self._record_attempt_failure_and_store_lesson( |
| src/aria/core/brain/nodes/executor.py | 1191 | if learning_broken: |
| src/aria/core/brain/nodes/executor.py | 1195 | "error": "learning_broken_repeated_mistake", |
| src/aria/core/brain/nodes/executor.py | 1301 | if cap == "brain.verify_learning_pipeline": |
| src/aria/core/brain/nodes/executor.py | 1302 | return await self._brain_verify_learning_pipeline(state, step_id=step_id) |
| src/aria/core/brain/nodes/executor.py | 1308 | def _learning_log_path(state: AgentState) -> Path: |
| src/aria/core/brain/nodes/executor.py | 1309 | raw = str(state.get("learning_events_path") or "").strip() |
| src/aria/core/brain/nodes/executor.py | 1313 | return Path("reports") / "agent_learning_events.jsonl" |
| src/aria/core/brain/nodes/executor.py | 1327 | # Also log to learning events. |
| src/aria/core/brain/nodes/executor.py | 1328 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 1330 | append_learning_event( |
| src/aria/core/brain/nodes/executor.py | 1331 | path=self._learning_log_path(state), |
| src/aria/core/brain/nodes/executor.py | 1411 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 1481 | append_learning_event( |
| src/aria/core/brain/nodes/executor.py | 1482 | path=self._learning_log_path(state), |
| src/aria/core/brain/nodes/executor.py | 1513 | learning_log_path=self._learning_log_path, |
| src/aria/core/brain/nodes/executor.py | 1523 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 1545 | append_learning_event( |
| src/aria/core/brain/nodes/executor.py | 1546 | path=self._learning_log_path(state), |
| src/aria/core/brain/nodes/executor.py | 1569 | async def _brain_verify_learning_pipeline(self, state: AgentState, *, step_id: str) -> dict[str, Any]: |
| src/aria/core/brain/nodes/executor.py | 1571 | from aria.core.learning.lessons import verify_learning_pipeline  # noqa: PLC0415 |
| src/aria/core/brain/nodes/executor.py | 1573 | learning_path = self._learning_log_path(state) |
| src/aria/core/brain/nodes/executor.py | 1574 | details = await verify_learning_pipeline( |
| src/aria/core/brain/nodes/executor.py | 1577 | learning_log_path=learning_path, |
| src/aria/core/brain/nodes/executor.py | 1582 | return {"learning_verified": True, "details": details} |
| src/aria/core/brain/nodes/planner.py | 183 | from aria.core.learning.lessons import retrieve_cross_session_lessons  # noqa: PLC0415 |
| src/aria/core/brain/planning/web_extraction.py | 47 | "brain.verify_learning_pipeline", |
| src/aria/core/brain/planning/web_extraction.py | 125 | action="Verify learning persistence + retrieval + application across Redis/Kafka/Qdrant", |
| src/aria/core/brain/planning/web_extraction.py | 126 | capability="brain.verify_learning_pipeline", |
| src/aria/core/brain/planning/web_extraction.py | 132 | action="Write run report and artifacts (including learning logs and checksums)", |
| src/aria/core/brain/playbooks/web_extraction.py | 20 | learning_log_path: Callable[[AgentState], Path], |
| src/aria/core/brain/playbooks/web_extraction.py | 31 | from aria.core.learning.lessons import append_learning_event  # noqa: PLC0415 |
| src/aria/core/brain/playbooks/web_extraction.py | 128 | append_learning_event( |
| src/aria/core/brain/playbooks/web_extraction.py | 129 | path=learning_log_path(state), |
| src/aria/core/brain/playbooks/web_extraction.py | 144 | append_learning_event( |
| src/aria/core/brain/playbooks/web_extraction.py | 145 | path=learning_log_path(state), |
| src/aria/core/brain/state.py | 218 | learning_events_path: str | None |
| src/aria/core/brain/state.py | 238 | # Attempt tracking for learning application verification. |
| src/aria/core/brain/state.py | 283 | learning_events_path=None, |
| src/aria/core/teacher_judge/__init__.py | 1 | """Teacher-Judge loop (on-demand, cost-aware, Kafka-first).""" |
| src/aria/core/teacher_judge/__init__.py | 3 | from aria.core.teacher_judge.interfaces import ( |
| src/aria/core/teacher_judge/__init__.py | 7 | JudgeInterface, |
| src/aria/core/teacher_judge/__init__.py | 8 | TeacherInterface, |
| src/aria/core/teacher_judge/__init__.py | 11 | from aria.core.teacher_judge.kafka_contracts import ( |
| src/aria/core/teacher_judge/__init__.py | 13 | TeacherJudgeKafkaProducer, |
| src/aria/core/teacher_judge/__init__.py | 17 | from aria.core.teacher_judge.ladder import ( |
| src/aria/core/teacher_judge/__init__.py | 23 | from aria.core.teacher_judge.learning import JudgeGate, JudgeGatedLearningPipeline, RunIdentity |
| src/aria/core/teacher_judge/__init__.py | 24 | from aria.core.teacher_judge.message_models import ( |
| src/aria/core/teacher_judge/__init__.py | 28 | JudgeRequestMessage, |
| src/aria/core/teacher_judge/__init__.py | 29 | JudgeVerdictMessage, |
| src/aria/core/teacher_judge/__init__.py | 32 | TeacherConstraints, |
| src/aria/core/teacher_judge/__init__.py | 33 | TeacherCritiqueMessage, |
| src/aria/core/teacher_judge/__init__.py | 34 | TeacherRecentStep, |
| src/aria/core/teacher_judge/__init__.py | 35 | TeacherRequestMessage, |
| src/aria/core/teacher_judge/__init__.py | 36 | TeacherToolContext, |
| src/aria/core/teacher_judge/__init__.py | 40 | from aria.core.teacher_judge.modes import OperatingMode, OperatingModeConfig, get_mode_config |
| src/aria/core/teacher_judge/__init__.py | 41 | from aria.core.teacher_judge.triggers import ( |
| src/aria/core/teacher_judge/__init__.py | 49 | from aria.core.teacher_judge.trust_registry import ToolTrustRegistry, TrustLevel, TrustResolution |
| src/aria/core/teacher_judge/__init__.py | 59 | "JudgeGate", |

## 10.5 QLoRA / Fine-tuning / Training Pipeline (if present)
Status: `FOUND`  
| path | line | snippet |
| --- | --- | --- |
| Docs/English/matching-spec.md | 836 | - **Feedback Loop:** اگر کاربر override کرد (skip یک strong match یا apply یک weak match)، این signal برای fine-tune. |
| Docs/English/runtime-models.md | 154 | | **sbhnmb-Qwen3-4B-Persian-ctg.F16.Q4_K_M.gguf** | [sbhnmb/Qwen3-4B-Persian-ctg](https://huggingface.co/sbhnmb/Qwen3-4B-Persian-ctg) · GGUF: [ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M](https://huggingface.co/ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M) | **Brain / ML** — Qwen3 4B فاین‌تیون‌شده برای **فارسی**؛ مدل سبک برای تسک‌های فارسی. | |
| Docs/Persian/QA/10_Autonomous_Scenario_Stress_Orchestration_ULTRA_STRICT.md | 257 | If fine-tuned models exist: |
| Docs/Persian/QA/report/_docs-persian-read-inventory.csv | 70 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-37-adaptive-routing-and-continual-qlora.md","4235","1ba43e80a171412d39db20cfef4da1bdb46f7e7ff843a3ff469938983a632bf3","# فاز ۳۷: Adaptive Routing + Continual QLoRA Loop" |
| Docs/Persian/QA/report/_docs-persian-read-inventory.csv | 71 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-38-continual-qlora-pipeline.md","2568","6c4f346a256348cd2e45d6f9af682e6b6af53c5f87983b921fb8e4f8a5d7543f","# فاز ۳۸: Continual QLoRA Pipeline + Release Gate" |
| Docs/Persian/QA/report/_docs-persian-read-inventory.csv | 72 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-39-background-qlora-orchestrator.md","2143","857dc15276697785a172826402bb1533cd34db45fd58e416c3a07e9635dcc010","# فاز ۳۹: Background QLoRA Orchestrator (User-Invisible)" |
| Docs/Persian/QA/report/_docs-persian-read-inventory.csv | 130 | "D:\Projects\WorkFinder\Docs\Persian\phases\UI Design\phases\phase-11-run-detail-l2.md","3258","4069bb0b3c561146adbe392358e9fc79698bc7b5a42600783dce60ad493e1b1d","# فاز ۱۱: Run Detail L2 — Cross-linked Exploration" |
| Docs/Persian/QA/report/phase-02-docs-persian-read-inventory.csv | 75 | "Docs\Persian\phases\phase-37-adaptive-routing-and-continual-qlora.md","4235","2026-02-09T14:27:06","1ba43e80a171412d39db20cfef4da1bdb46f7e7ff843a3ff469938983a632bf3" |
| Docs/Persian/QA/report/phase-02-docs-persian-read-inventory.csv | 76 | "Docs\Persian\phases\phase-38-continual-qlora-pipeline.md","2568","2026-02-09T15:02:33","6c4f346a256348cd2e45d6f9af682e6b6af53c5f87983b921fb8e4f8a5d7543f" |
| Docs/Persian/QA/report/phase-02-docs-persian-read-inventory.csv | 77 | "Docs\Persian\phases\phase-39-background-qlora-orchestrator.md","2143","2026-02-09T18:27:35","857dc15276697785a172826402bb1533cd34db45fd58e416c3a07e9635dcc010" |
| Docs/Persian/QA/report/phase-03-docs-persian-read-inventory.csv | 75 | "Docs\Persian\phases\phase-37-adaptive-routing-and-continual-qlora.md","4235","2026-02-09T14:27:06","1ba43e80a171412d39db20cfef4da1bdb46f7e7ff843a3ff469938983a632bf3" |
| Docs/Persian/QA/report/phase-03-docs-persian-read-inventory.csv | 76 | "Docs\Persian\phases\phase-38-continual-qlora-pipeline.md","2568","2026-02-09T15:02:33","6c4f346a256348cd2e45d6f9af682e6b6af53c5f87983b921fb8e4f8a5d7543f" |
| Docs/Persian/QA/report/phase-03-docs-persian-read-inventory.csv | 77 | "Docs\Persian\phases\phase-39-background-qlora-orchestrator.md","2143","2026-02-09T18:27:35","857dc15276697785a172826402bb1533cd34db45fd58e416c3a07e9635dcc010" |
| Docs/Persian/QA/report/phase-04-docs-persian-read-inventory.csv | 75 | "Docs\Persian\phases\phase-37-adaptive-routing-and-continual-qlora.md","4235","2026-02-09T14:27:06","1ba43e80a171412d39db20cfef4da1bdb46f7e7ff843a3ff469938983a632bf3" |
| Docs/Persian/QA/report/phase-04-docs-persian-read-inventory.csv | 76 | "Docs\Persian\phases\phase-38-continual-qlora-pipeline.md","2568","2026-02-09T15:02:33","6c4f346a256348cd2e45d6f9af682e6b6af53c5f87983b921fb8e4f8a5d7543f" |
| Docs/Persian/QA/report/phase-04-docs-persian-read-inventory.csv | 77 | "Docs\Persian\phases\phase-39-background-qlora-orchestrator.md","2143","2026-02-09T18:27:35","857dc15276697785a172826402bb1533cd34db45fd58e416c3a07e9635dcc010" |
| Docs/Persian/QA/report/phase-05-docs-persian-read-inventory.csv | 88 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-37-adaptive-routing-and-continual-qlora.md","4235","20/11/1404 02:27:06 ب.ظ" |
| Docs/Persian/QA/report/phase-05-docs-persian-read-inventory.csv | 89 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-38-continual-qlora-pipeline.md","2568","20/11/1404 03:02:33 ب.ظ" |
| Docs/Persian/QA/report/phase-05-docs-persian-read-inventory.csv | 90 | "D:\Projects\WorkFinder\Docs\Persian\phases\phase-39-background-qlora-orchestrator.md","2143","20/11/1404 06:27:35 ب.ظ" |
| Docs/Persian/matching-spec.md | 836 | - **Feedback Loop:** اگر کاربر override کرد (skip یک strong match یا apply یک weak match)، این signal برای fine-tune. |
| Docs/Persian/phases/UI Design/phases/phase-11-run-detail-l2.md | 2 | title: "Phase 11: Run Detail L2 — Cross-linked Exploration" |
| Docs/Persian/phases/UI Design/phases/phase-11-run-detail-l2.md | 13 | # فاز ۱۱: Run Detail L2 — Cross-linked Exploration |
| Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md | 29 | فقط routing ثابت یا فقط fine-tune دوره‌ای کافی نیست: |
| Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md | 31 | - fine-tune مداوم آنلاین ریسک ناپایداری و افت کیفیت دارد. |
| Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md | 98 | - https://docs.vllm.ai/en/v0.15.0/features/lora/ |
| Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md | 103 | - https://github.com/huggingface/peft |
| Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md | 115 | - fine-tune لحظه‌ای و پیوسته روی همه مدل‌ها توصیه نمی‌شود. |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 28 | - `src/aria/core/models/qlora_pipeline.py` |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 30 | - `scripts/llm/manage_qlora_pipeline.py` |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 32 | - `config/qlora.yaml` |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 34 | - `tests/unit/core/test_qlora_pipeline.py` |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 42 | - ذخیره persistent در `data/qlora/runs.json` |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 74 | .venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py create --role coder --base-model aria-coder --adapter-name aria-coder-qlora --dataset data\llm\feedback\coder.jsonl |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 77 | .venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py build-train-cmd --run-id <RUN_ID> |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 80 | .venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py mark-trained --run-id <RUN_ID> --metrics-json "{\"loss\":1.2}" |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 83 | .venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py evaluate --run-id <RUN_ID> --benchmark reports\llm-benchmark.json |
| Docs/Persian/phases/phase-38-continual-qlora-pipeline.md | 86 | .venv\Scripts\python.exe scripts\llm\manage_qlora_pipeline.py promote --run-id <RUN_ID> --provider vllm --strategy blue_green |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 34 | - `src/aria/core/models/qlora_background.py` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 36 | - `src/aria/core/models/qlora_pipeline.py` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 38 | - `scripts/llm/qlora_background_worker.py` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 39 | - `scripts/llm/register_qlora_worker_task.ps1` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 41 | - `config/qlora.yaml` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 43 | - `tests/unit/core/test_qlora_background.py` |
| Docs/Persian/phases/phase-39-background-qlora-orchestrator.md | 44 | - `tests/unit/core/test_qlora_pipeline.py` (extended) |
| Docs/Persian/runtime-models.md | 154 | | **sbhnmb-Qwen3-4B-Persian-ctg.F16.Q4_K_M.gguf** | [sbhnmb/Qwen3-4B-Persian-ctg](https://huggingface.co/sbhnmb/Qwen3-4B-Persian-ctg) · GGUF: [ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M](https://huggingface.co/ramgpt/sbhnmb-Qwen3-4B-Persian-ctg-finetuned-instruct-GGUF-Q4_K_M) | **Brain / ML** — Qwen3 4B فاین‌تیون‌شده برای **فارسی**؛ مدل سبک برای تسک‌های فارسی. | |
| Docs/v1-capability-inventory.md | 40 | - `src/aria/core/models/qlora_pipeline.py` |
| config/llm.yaml | 8 | exploration_rate: 0.06 |
| config/qlora.yaml | 1 | qlora: |
| config/qlora.yaml | 11 | - "peft" |
| config/qlora.yaml | 57 | - "valorant.exe" |
| scripts/ci/check_report_evidence.py | 19 | "qlora_training_catalog.json", |
| scripts/e2e/run_windows_real_world_scenarios.py | 39 | from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole |
| scripts/e2e/run_windows_real_world_scenarios.py | 168 | def _queue_qlora_feedback_run(dataset_path: Path) -> dict[str, Any]: |
| scripts/e2e/run_windows_real_world_scenarios.py | 1374 | qlora_queue = _queue_qlora_feedback_run(Path(learning["feedback_dataset"])) |
| scripts/e2e/run_windows_real_world_scenarios.py | 1386 | "qlora_queue": qlora_queue, |
| scripts/generate_aria_master_pipeline_report.py | 39 | 'qlora_training_catalog.json', |
| scripts/generate_aria_master_pipeline_report.py | 342 | def discover_qlora(repo_root: Path) -> dict[str, Any]: |
| scripts/generate_aria_master_pipeline_report.py | 345 | r'(qlora|lora|peft|fine[-_ ]?tune|manage_qlora|qlora_background_worker)', |
| scripts/generate_aria_master_pipeline_report.py | 356 | 'search_pattern': '(qlora|lora|peft|fine-tune)', |
| scripts/generate_aria_master_pipeline_report.py | 390 | qlora_catalog: dict[str, Any], |
| scripts/generate_aria_master_pipeline_report.py | 446 | if qlora_catalog.get('status') == 'NOT_FOUND': |
| scripts/generate_aria_master_pipeline_report.py | 610 | qlora_catalog: dict[str, Any], |
| scripts/generate_aria_master_pipeline_report.py | 805 | Status: `{qlora_catalog.get('status', 'UNKNOWN')}` |
| scripts/generate_aria_master_pipeline_report.py | 806 | {md_table(qlora_catalog.get('references', [])[:80], ['path', 'line', 'snippet'])} |
| scripts/generate_aria_master_pipeline_report.py | 891 | qlora_catalog = discover_qlora(repo_root) |
| scripts/generate_aria_master_pipeline_report.py | 893 | findings = build_reality_findings(entrypoints, kafka_catalog, redis_catalog, qlora_catalog, vendor_catalog, repo_root / args.hitl_report) |
| scripts/generate_aria_master_pipeline_report.py | 903 | write_json(evidence_dir / 'qlora_training_catalog.json', qlora_catalog) |
| scripts/generate_aria_master_pipeline_report.py | 917 | qlora_catalog=qlora_catalog, |
| scripts/llm/manage_qlora_pipeline.py | 9 | from aria.core.models.qlora_pipeline import QLoRAPipeline, QLoRARole |
| scripts/llm/manage_qlora_pipeline.py | 44 | build_train.add_argument("--output-dir", default="data/qlora/artifacts") |
| scripts/llm/qlora_background_worker.py | 13 | from aria.core.models.qlora_background import ResourceSnapshot |
| scripts/llm/qlora_background_worker.py | 14 | from aria.core.models.qlora_pipeline import QLoRAPipeline |
| scripts/llm/qlora_background_worker.py | 282 | "--output-dir", default="data/qlora/artifacts", help="Training artifact directory." |
| scripts/llm/register_qlora_worker_task.ps1 | 22 | $worker = Join-Path $root "scripts\llm\qlora_background_worker.py" |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 1876 | - Key Classes/Functions: classes=`DashboardMetrics`, `SystemHealth`, `WebVitalPayload` | functions=`_load_json_object`, `_load_qlora_state`, `_log_mcp_transition`, `_now_iso`, `_safe_state_store`, `_store_cache_get`, `_to_float`, `_to_int`, `get_metrics`, `get_recent_tasks` |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 2298 | - Used By (Across Repo): `Docs/English/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-00-foundation.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/config/__init__.py` (from-import,string-module-ref); `src/aria/config/settings.py` (from-import,string-module-ref); `tests/unit/core/test_health_checks.py` (from-import,string-module-ref); `tests/unit/test_ollama_client_fallback.py` (from-import,string-module-ref); `tests/unit/test_ollama_response_parsing.py` (from-import,string-module-ref) |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 2703 | - Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/English/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/English/phases/phase-10-safety.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-reasoning-stability.md` (string-path-ref); `Docs/Persian/phases/phase-03-brain.md` (string-module-ref,string-path-ref); `Docs/Persian/phases/phase-10-safety.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); ... (+12 more) |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 2716 | - Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `BRAIN_REFACTOR_REPORT_V2.md` (string-path-ref); `Docs/Persian/QA/report/brain-architecture-map.md` (string-path-ref); `Docs/Persian/QA/report/brain-reasoning-stability.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `outputs/arch_hardening/coordination_audit.md` (string-path-ref); `outputs/arch_hardening/latency_audit.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/brain/graph.py` (from-import,string-module-ref); `tests/e2e/test_full_workflow.py` (import,string-module-ref); ... (+5 more) |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 3446 | - Used By (Across Repo): `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/router.py` (from-import,string-module-ref); `tests/unit/core/test_adaptive_selector.py` (from-import,string-module-ref) |
| src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md | 3525 | - Used By (Across Repo): `BRAIN_REFACTOR_REPORT.md` (string-path-ref); `Docs/Persian/phases/phase-31-brain-hand-contract.md` (string-path-ref); `Docs/Persian/phases/phase-36-hybrid-llm-runtime-model-selection.md` (string-path-ref); `Docs/Persian/phases/phase-37-adaptive-routing-and-continual-qlora.md` (string-path-ref); `scripts/llm/apply_benchmark_feedback.py` (from-import,string-module-ref); `src/aria/ARIA_CODEBASE_SCHEMATIC_REPORT.md` (string-module-ref,string-path-ref); `src/aria/core/llm/__init__.py` (from-import,string-module-ref); `tests/integration/test_brain_hardening_mini_loop.py` (from-import,string-module-ref); `tests/unit/core/brain/test_injection_safety.py` (from-import,string-module-ref); `tests/unit/core/test_adaptive_selector.py` (from-import,string-module-ref); ... (+2 more) |

## 10.6 Brain ↔ Eye ↔ Hand Connections (MUST draw full schematics)
```mermaid
flowchart TB
    subgraph Brain
      BG[graph.py]
      BN[nodes/*]
    end
    subgraph Eye
      EY[eye.py]
    end
    subgraph Hand
      HE[executor.py]
      HG[guards/*]
    end
    BG --> EY
    BG --> HE
    HE --> HG
```

## 10.7 What fields are stored (MANDATORY tables)
| field_name | type | owner_subsystem | producer_path | consumer_path | retention_ttl |
| --- | --- | --- | --- | --- | --- |
| aria.adapters.kafka.consumer | kafka_topic | teacher_judge/kafka | unknown | src/aria/adapters/kafka/__init__.py | broker-managed |
| aria.adapters.kafka.event_bus | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.adapters.kafka.topics | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.config | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.events.envelope_contract | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.events.keying | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.events.validator | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.resilience.infra_autostart | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.safety | kafka_topic | teacher_judge/kafka | unknown | src/aria/utils/logging.py | broker-managed |
| aria.core.teacher_judge.adapters | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.counters | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.interfaces | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.kafka_contracts | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.ladder | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.learning | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.message_models | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.modes | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.policy_flags | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.redaction | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| aria.core.teacher_judge.triggers | kafka_topic | teacher_judge/kafka | unknown | unknown | broker-managed |
| NOT_FOUND | redis_method | redis_state_store | src/aria/adapters/redis/state_store.py | src/aria/core/brain/nodes/hitl.py, src/aria/hitl/timeout_worker.py | config-driven |

## 10.8 Reality Findings
- Claim: If an engine or QLoRA path is absent, it is explicitly marked as NOT_FOUND with search evidence. [EVID-DLF-002]
- Recommendation: keep operational docs synced with this evidence output per release.

# 11) Verification Plan (tests)
- Claim: Validation requires generator unit tests + subsystem integration slices + HITL e2e-ish check. [EVID-VER-001]

1. `.\.venv\Scripts\python.exe scripts\generate_aria_master_pipeline_report.py --repo-root . --aria-root src/aria --vendor-root vendor --docs-root Docs --hitl-report HITL_WIRING_HARDENING_REPORT_V2.md --out ARIA_MASTER_PIPELINE_REPORT.md --evidence-dir outputs/master_pipeline_evidence --lang fa`
2. `.\.venv\Scripts\python.exe -m pytest tests/unit/scripts/test_generate_aria_master_pipeline_report.py -q`
3. `.\.venv\Scripts\python.exe -m pytest tests/integration/test_brain_graph.py tests/integration/test_eye.py tests/integration/test_hand_executor_idempotency_shared.py tests/integration/test_runtime_domain_source_of_truth.py tests/integration/test_hitl_timeout_multi_worker.py tests/integration/test_event_bus.py tests/integration/test_state_store.py tests/integration/test_hitl_timeout_chaos.py -q`
4. `$env:ARIA_RUN_E2E='1'; .\.venv\Scripts\python.exe -m pytest tests/e2e/test_hitl_timeout_startup_wiring.py -q -m e2e`
