# Phase 10 Staging -> Production Runbook

## Preconditions
1. Phase 0..9 required checks are green.
2. Phase10 gate `phase10/load_soak_canary_gate` is green.
3. Evidence bundle exists under `evidence/phase10/`.

## Deployment order
1. Deploy candidate to staging.
2. Run Phase10 smoke load + drills.
3. Validate dashboards/alerts and runbook links.
4. Start canary: `1% -> 5% -> 25% -> 50% -> 100%`.

## Required attribution fields
- `journey_id`
- `rollout_cohort`
- `flag_set_version`

## Rollback triggers
- Error-rate spike beyond threshold.
- Latency p95 burn over budget.
- DLQ spike correlated to candidate cohort.
- Retry depth runaway / ordered-retry hot key pressure.
- Teacher/Judge cost drift beyond policy.

## Secret handling
- Never commit secrets.
- Use environment/secret manager only.
- Token responses must remain `Cache-Control: no-store`.

## Verification command
```powershell
.\.venv\Scripts\python.exe scripts\ci\check_phase10_load_soak_canary_gates.py --repo-root . --run-smoke --run-drills --run-internal-tools
```
