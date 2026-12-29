# Phase 01 Context Understanding

Date: 2026-02-20

## Architecture summary

- API entrypoint: `src/aria/api/main.py` (FastAPI app, middleware, routes, WS mount).
- Brain orchestration: `src/aria/core/brain/graph.py` (planner/observer/reasoner/executor/hitl).
- Eventing: `src/aria/adapters/kafka/event_bus.py`.
- State persistence: `src/aria/adapters/redis/state_store.py`.
- MCP integration and health diagnostics: `src/aria/core/mcp/client.py`.
- WarmUp orchestration: `src/aria/core/warmup/manager.py` and `src/aria/api/routes/warmup.py`.

## Boot sequence (observed)

1. FastAPI startup initializes middleware/routes.
2. Lifespan starts HITL timeout worker.
3. WebSocket app starts event consumer loop on WS app lifecycle.
4. On Brain run, infra preflight enforces Redis/Kafka/Qdrant readiness.
5. WarmUp checks are available through `/api/warmup/run` (manual trigger), status via `/api/warmup/status`.

## Dependency graph (runtime)

- API -> Redis (state flags/session/HITL state)
- API -> Kafka (event emit/consume for WS stream)
- API -> MCP client health (desktop gating)
- Brain -> preflight checks (Redis/Kafka/Qdrant) -> graph execution
- HITL timeout worker -> Redis pending set -> session fail-safe events

## Known historical infrastructure issues (from prior reports)

- Mem0 response-shape mismatch caused empty experience IDs (`phase-02-report.md`).
- WebSocket enum/timestamp mismatch regressions (`phase-13-report.md`).
- Kafka readiness check absent in readiness probe in earlier phase and later fixed (`phase-13-report.md`).
- Resource cleanup leaks around WS/event-bus shutdown paths (`phase-35-report.md`).

## Determinism risk baseline

- Qdrant version/data compatibility risk with persisted volume.
- Healthcheck implementation drift risk (tool availability inside images).
- MCP disconnected state can leave warmup in `completed_with_failures` unless MCP server is started.

## Evidence

- `Docs/Persian/QA/report/master-execution-context.md`
- `Docs/Persian/QA/report/_docs-persian-read-inventory.csv`
- `Docs/Persian/QA/report/_root-reports-read-summary.txt`
