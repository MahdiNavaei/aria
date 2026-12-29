# Section 1 - Smoke Respond-Only Test

Generated: 2026-02-20

## Scenario
- Domain: `generic`
- Prompt: `سلام. فقط یک کلمه بگو: آماده`

## Evidence
- WS event log: `Docs/Persian/QA/report/phase-05-e2e/smoke-ws-events.json`
- Screenshot: `Docs/Persian/QA/report/phase-05-e2e/screenshot-baseline.png`

## Observed Timeline
- First message: 0.0283s
- Terminal status: 0.0884s
- Terminal payload includes `last_response=آماده`

## Contract Checks
- `session.started/session.ended` equivalent lifecycle statuses emitted: PASS
- Output preserved through terminal status payload: PASS
- No stuck running state: PASS
- No reset before display: PASS

## Verdict
PASS
