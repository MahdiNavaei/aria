# Phase 9 Rollback Triggers

## Trigger Classes
- Error-rate spike
- Golden-path SLO burn (time-to-value)
- DLQ spike correlated to Phase9 flags
- Latency/CWV budget violations

## Action
- Roll back latest canary stage
- Keep learning auto-apply protections unchanged
- Preserve incident trail with reason codes
