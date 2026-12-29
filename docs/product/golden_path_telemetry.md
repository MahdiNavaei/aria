# Golden Path Telemetry (Phase 9)

## Journey Events
- `golden_path_started`
- `golden_path_run_created`
- `golden_path_execution_started`
- `golden_path_report_ready`
- `golden_path_share_ready`
- `golden_path_failed`

## Required Dimensions
- `journey_id`
- `run_id`
- `trace_id`
- `rollout_cohort`
- `flag_set_version`

## Time-To-Value Metric
- Metric: `aria_phase9_time_to_value_seconds`
- Compute: `share_ready_ts - started_ts`
- SLO Target: p95 <= 300 seconds

## Permission Metrics
- `aria_permission_partial_grant_total`
- `aria_permission_denied_total`
- `aria_permission_reauth_success_total`
- `aria_permission_revoked_total`

## Reliability Correlation
Golden path events must be joinable with:
- Kafka lag
- retry tiers depth
- DLQ spikes
- HITL pending counts
