# Soak Monitoring Plan (24h / 48h)

## Objective
Validate operational stability before real-user load by monitoring user impact, platform health, and reliability controls under sustained traffic.

## Load Profiles
### 24h Soak
- steady baseline: 5-10 runs/min
- burst every hour: 3x baseline for 10 minutes

### 48h Soak
- steady baseline: 8-15 runs/min
- burst every 2h: 4x baseline for 15 minutes
- controlled failure injections (transient adapter timeout)

## Watch Metrics and Limits
- Kafka lag envelope: no sustained lag > 5000 for 10m
- Redis latency: avg command latency < 50ms sustained
- HITL pending backlog: < 100 pending for > 20m
- Teacher/Judge budget:
  - call rate stable (no explosion)
  - token/cost drift <= 20% from baseline
- DLQ growth: no sustained upward trend without replay recovery
- Replay determinism: no hash mismatch events

## Success Criteria
- No SLO budget burn beyond alerting thresholds
- No retry runaway / ordered-key hot-key lockup
- No duplicate side-effect indicators
- Quarantine count bounded and recoverable

## Hourly On-call Checklist
1. Check Overview dashboard for SLO and latency trend.
2. Check Kafka lag + retry barrier pressure.
3. Check Redis latency + HITL backlog.
4. Check Teacher/Judge latency/cost/accept-rate.
5. Check DLQ/quarantine trend and replay outcomes.
6. Record snapshot in soak report.

## Escalation Triggers
- Any page-level alert firing > 15m
- SLO burn sustained > 30m
- DLQ runaway without recovery path
- Deterministic replay mismatch

## Output Artifact
- schema: `observability/soak/soak_report.schema.json`
- sample: `observability/soak/soak_report.sample.json`
