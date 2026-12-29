# Phase 06 Reliability Proof

## Pass/Fail Matrix
| Scenario | Runs | Pass | Fail | Flake | Median Latency | Notes |
|---|---:|---:|---:|---:|---:|---|
| scenario-01 | 3 | 3 | 0 | 0 | 45.124 ms | `pass` |
| scenario-02 | 3 | 3 | 0 | 0 | 1.460 ms | `pass` |
| scenario-03 | 3 | 3 | 0 | 0 | 27.749 ms | `pass` |
| scenario-04 | 3 | 3 | 0 | 0 | 2.120 ms | `pass` |
| scenario-05 | 3 | 3 | 0 | 0 | 2.420 ms | `pass` |
| scenario-06 | 3 | 3 | 0 | 0 | 2.242 ms | `pass` |

## Failure Taxonomy Distribution
- `{}`

## Stability Score
- Correctness (40): `40.0`
- Determinism (20): `20.0`
- Auto-triage accuracy (15): `15.0`
- Auto-retest stability (15): `15.0`
- Governance correctness (10): `10.0`
- Total (100): `100.0`

## Recommendation
- Recommendation: `GO` for deterministic fixture-backed autonomous scenario validation.
- Constraint: Digikala scenario is fixture-backed (`local_fixture`) to avoid non-deterministic external dependency.

## Evidence Index
- `artifacts/dashboards/phase06_execution_summary.json`
- `artifacts/engine/runner.log`
- `phase-06-scenarios/*.md`
