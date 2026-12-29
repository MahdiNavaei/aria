# judge-accept-rate-collapse.md

## Trigger
Describe triggering alert and impact.

## Immediate Checks
1. Open linked dashboard.
2. Confirm scope by un_id, 	opic, component.
3. Check correlated trace/log events.

## Actions
1. Apply safe mitigations first.
2. Validate policy/safety constraints remain enforced.
3. Escalate if page severity persists.

## Verification
- Metric returns below threshold.
- No new DLQ/quarantine runaway.
- User-visible impact recovers.

## Evidence
Record command output, dashboard snapshot time window, and trace IDs.
