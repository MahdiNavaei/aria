# Warm-Up Manager Summary

## Design

The `WarmUpManager` provides a readiness flow so the first user run does not fail silently. It runs five checks:

1. **Redis** – ping via state store
2. **Kafka** – connectivity check (socket to bootstrap server)
3. **Ollama** – fast probe (tags + optional model check) with `fast=True`
4. **MCP** – `/api/mcp/status` probe via `get_mcp_client().get_health_snapshot()` (no navigation)
5. **WebSocket** – readiness marker (`set_ws_ready(True)` by default)

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/warmup/status` | Returns `{state, last_run_ts, last_run_id, checks, failures}` |
| POST | `/api/warmup/run` | Triggers warmup async; returns `{run_id, state: "running"}` immediately |

## Metrics

- `aria_warmup_runs_total` – total warmup runs
- `aria_warmup_failures_total` – total check failures across runs
- `aria_warmup_duration_ms` – histogram of warmup duration

## How to Run

```bash
# Trigger warmup (async)
curl -X POST http://localhost:8000/api/warmup/run

# Check status
curl http://localhost:8000/api/warmup/status
```

## Tests Executed

| Test | Location | Result |
|------|----------|--------|
| `test_warmup_status_schema` | `tests/unit/core/test_warmup.py` | PASSED |
| `test_warmup_run_triggers_checks` | `tests/unit/core/test_warmup.py` | PASSED |
| `test_warmup_status_schema` (API) | `tests/integration/test_api.py` | PASSED |
| `test_warmup_run_returns_run_id` | `tests/integration/test_api.py` | PASSED |
