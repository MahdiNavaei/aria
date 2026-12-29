# Replay Historical Failures (scenario-05)

## Result
- Final status: `pass`
- Baseline: pass=3 fail=0
- Retest: pass=0 fail=0
- Flake detected: `false`
- Median duration (ms): `2.419999917037785`

## Attempt Evidence
| Attempt | Pass | Triage | Attempt Record | Kafka | WS | DB | Runner Log |
|---|---|---|---|---|---|---|---|
| baseline-01 | `true` | `PASS` | `artifacts/scenarios/scenario-05/baseline-01/attempt_record.json` | `artifacts/traces/kafka/scenario-05-baseline-01.json` | `artifacts/traces/ws/scenario-05-baseline-01.json` | `artifacts/traces/db/scenario-05-baseline-01.json` | `artifacts/engine/runner-logs/scenario-05-baseline-01.log` |
| baseline-02 | `true` | `PASS` | `artifacts/scenarios/scenario-05/baseline-02/attempt_record.json` | `artifacts/traces/kafka/scenario-05-baseline-02.json` | `artifacts/traces/ws/scenario-05-baseline-02.json` | `artifacts/traces/db/scenario-05-baseline-02.json` | `artifacts/engine/runner-logs/scenario-05-baseline-02.log` |
| baseline-03 | `true` | `PASS` | `artifacts/scenarios/scenario-05/baseline-03/attempt_record.json` | `artifacts/traces/kafka/scenario-05-baseline-03.json` | `artifacts/traces/ws/scenario-05-baseline-03.json` | `artifacts/traces/db/scenario-05-baseline-03.json` | `artifacts/engine/runner-logs/scenario-05-baseline-03.log` |

## Validator Artifacts
- Artifact: `artifacts/validators/artifact/`
- Kafka: `artifacts/validators/kafka/`
- WS: `artifacts/validators/ws/`
- DB: `artifacts/validators/db/`

## Traceability
- Engine summary: `artifacts/dashboards/phase06_execution_summary.json`
- Global runner log: `artifacts/engine/runner.log`
