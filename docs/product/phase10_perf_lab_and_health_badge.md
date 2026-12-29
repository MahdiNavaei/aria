# Phase10 Perf Lab + Golden Path Health Badge

## Perf Lab
- Endpoint: `GET /api/dev/perf-lab/run-detail`
- Purpose: generate worst-case run-detail payload for regression checks.
- Supports lazy loading assertions via `include_deferred` query.

## Golden Path Health Badge
- Endpoint: `GET /api/dev/golden-path-health`
- Source: evidence + perf baseline (`evidence/phase9/e2e_gate_result.json`, `observability/perf/baseline_perf_snapshot.json`)
- Outputs: status, `time_to_value_seconds`, CWV measured/target values.

## Flags
- `PHASE10_PERF_LAB_ENABLED`
- `PHASE10_GOLDEN_PATH_HEALTH_BADGE_ENABLED`

## Environment
Both endpoints are disabled in production.
