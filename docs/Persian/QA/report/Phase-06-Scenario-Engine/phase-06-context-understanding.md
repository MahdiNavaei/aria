# Phase 06 Context Understanding

- Generated at: `2026-02-23T19:35:03.474404+00:00`
- Blueprint: `Docs/Persian/QA/ARIA_QA_Phase_06_Autonomous_Scenario_Engine.md`
- Engine source path: `scripts/engine/`
- Output base path: `Docs/Persian/QA/report/Phase-06-Scenario-Engine/`

## Entrypoints and Preconditions
- Runner command: `python -m scripts.engine.runner --repo-root . --phase-dir Docs/Persian/QA/report/Phase-06-Scenario-Engine --baseline-attempts 3 --seed 6060`
- Specs source: `artifacts/engine/specs/*.yaml`
- Scenario execution is deterministic and fixture-backed for network-sensitive flows (Digikala fixture).

## Evidence Sources
- Artifacts: `artifacts/scenarios/<scenario>/<attempt>/runtime_output/*`
- Kafka traces: `artifacts/traces/kafka/*.json`
- WS traces: `artifacts/traces/ws/*.json`
- DB snapshots: `artifacts/traces/db/*.json`
- Validator outputs: `artifacts/validators/{artifact,kafka,ws,db}/*.json`
- Triage outputs: `artifacts/triage/reports/*.json`, `artifacts/triage/diffs/*.json`

## Replay and Golden Traces
- Replay scenario consumes phase-01 golden fingerprint: `Docs/Persian/QA/report/phase-01/artifacts/phase-01/fingerprints/execution_error.json`.
- Replay output artifacts: `runtime_output/replay_pre_fix.json`, `runtime_output/replay_post_fix.json`, `runtime_output/replay_diff.json`.
