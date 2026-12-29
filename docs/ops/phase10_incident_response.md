# Phase 10 Incident Response (Load/Canary/Kill-Switch)

## Triage order
1. Confirm canary cohort impacted (`rollout_cohort`).
2. Check DLQ and retry depth trend.
3. Check breaker transitions and Redis contention.
4. Apply relevant kill switch.

## Kill switches
- `PHASE9_KILL_SWITCH_DISABLE_HAND_EXECUTION`
- `PHASE9_KILL_SWITCH_DISABLE_TEACHER_JUDGE`
- `PHASE9_KILL_SWITCH_DISABLE_LEARNING_APPLY`
- `PHASE9_KILL_SWITCH_QUARANTINE_NEW_RUNS`
- `PHASE10_KILL_SWITCH_DISABLE_RETRY_ESCALATION`
- `PHASE10_KILL_SWITCH_DISABLE_ORDERED_RETRY`
- `PHASE10_KILL_SWITCH_DISABLE_REMOTE_RUNNER`

## Drill command
```powershell
.\.venv\Scripts\python.exe scripts\drills\run_phase10_incident_drills.py --repo-root . --out-dir evidence/phase10
```

## Recovery sequence
1. Pause canary rollout.
2. Enable containment kill switch(es).
3. Quarantine affected runs.
4. Replay quarantined runs with dry-run first.
5. Decide rollback/promote based on evidence.
