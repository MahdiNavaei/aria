# Alerting Policy (Phase 8)

## Routing and Severity
- `severity=page`: immediate user impact or core platform failure mode.
- `severity=ticket`: actionable degradation, not immediate outage.

## Alert Sources
- Prometheus-style rule file: `observability/alerts/phase8_alerts.yml`
- Existing webhook endpoint: `src/aria/api/routes/alerts.py`

## Escalation
1. Page alerts -> on-call immediately.
2. Ticket alerts -> create incident ticket and monitor for escalation to page.
3. Always include runbook link and dashboard pointer in alert annotations.

## Required Annotation Fields
- `summary`
- `description`
- `dashboard`
- `runbook`

Missing fields are treated as gate failure by `scripts/ci/check_phase8_ops_gates.py`.

## Silence Policy
- Silences are allowed only with incident ID.
- Max silence window: 2h (page), 8h (ticket).
- Silencing must include reason and owner.

## Noise Controls
- Prefer burn-rate/sustained windows (`for:`) over instant spikes.
- Avoid high-cardinality labels in alert expressions.

## Related Runbooks
- `Docs/ops/runbooks/*.md`
- `docs/ops/run-debugging-playbook.md`
- `docs/ops/quarantine-and-replay.md`
