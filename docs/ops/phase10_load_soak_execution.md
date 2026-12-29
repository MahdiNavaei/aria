# Phase 10 Load/Soak Execution Guide

## Purpose
Execute deterministic-safe load/stress/spike/soak validation for V1 launch readiness.

## Modes
- `smoke` (CI-safe, short, non-destructive)
- `full` (staging, longer profile)

## Commands
```powershell
Set-Location D:\Projects\WorkFinder
$env:PYTHONPATH='src'

# D1 observability baseline
.\.venv\Scripts\python.exe scripts\phase10\collect_observability_baseline.py --repo-root . --out-dir evidence/phase10

# D2..D7 profiles/evidence
.\.venv\Scripts\python.exe scripts\phase10\run_phase10_profiles.py --repo-root . --mode smoke --out-dir evidence/phase10

# D8 drills
.\.venv\Scripts\python.exe scripts\drills\run_phase10_incident_drills.py --repo-root . --out-dir evidence/phase10

# D9 internal tools
.\.venv\Scripts\python.exe scripts\phase10\validate_internal_tools.py --repo-root . --out-dir evidence/phase10
```

## Pass/Fail SLO thresholds
- API `p95 <= 850ms`
- Error rate `<= 2%`
- DLQ rate `<= 5/min`
- Kafka lag bounded (`<= 500` synthetic bound)
- Redis lock acquisition `p95 <= 40ms`
- Teacher/Judge latency `p95 <= 1500ms`

## Safety defaults
- Safe adapters/stubs first.
- No destructive external side effects in CI.
- Real integrations only via explicit env/config rollout.
