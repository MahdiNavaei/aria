# Phase 01 Determinism Report

Date: 2026-02-20

## Determinism checks executed

- Backend restart cycle: 5 runs
- Warmup cycle: 2 runs
- WS lifecycle deterministic reducer tests
- Phase 01 regression suite (63 tests)

## Results

- Backend ready in all 5 restarts.
- Startup markers stable across all runs.
- Warmup check order deterministic.
- WS lifecycle transition tests passed.
- Regression suite: `63 passed`.

## Variance analysis

- Startup timing variance observed (`~1.54s`) but without state/order divergence.
- No nondeterministic branch behavior observed in tested cases.

## Determinism score

**91/100**

Rationale:
- Strong ordering consistency and passing deterministic tests.
- Minor timing jitter under repeated cold/warm starts.

## Evidence files

- `phase-01-determinism-runs.json`
- `phase-01-warmup-runs-clean.json`
- `phase-01-regression-suite.txt`
