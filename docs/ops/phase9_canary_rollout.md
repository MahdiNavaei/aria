# Phase 9 Canary Rollout

## Stages
- 1% -> 5% -> 25% -> 50% -> 100%

## Required Attribution
Every run/event in canary path includes:
- `rollout_cohort`
- `flag_set_version`
- `journey_id`

## Promotion Gate
Promote only when:
- error rate within budget
- latency budgets green
- DLQ/retry spike absent
