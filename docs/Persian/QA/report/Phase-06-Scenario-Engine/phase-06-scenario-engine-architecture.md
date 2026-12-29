# Phase 06 Scenario Engine Architecture

## Modules
- Spec Loader: `scripts/engine/spec_loader.py`
- Runner/Orchestrator: `scripts/engine/runner.py`
- Scenarios Registry: `scripts/engine/scenarios/__init__.py`
- Validators: `scripts/engine/validators.py`
- Triage: `scripts/engine/triage.py`

## State Machine
1. Load all specs.
2. For each scenario, run 3 baseline attempts.
3. Persist runtime traces/artifacts.
4. Run 4-layer validators (artifact/kafka/ws/db).
5. Classify failures with deterministic taxonomy.
6. On failure, run bounded retest loop (max_retries, stop on repeated signature).
7. Emit summary dashboard and scenario reports.

## Determinism Controls
- Deterministic run_id/correlation_id generation.
- Stable failure signature hash from triage inputs.
- Fixture-backed Digikala extraction (`artifacts/engine/configs/digikala_fixture.html`).
- No unbounded sleep; bounded timeout per scenario from spec.
