# Phase 06 Scenario DSL

## Format
- YAML files under `artifacts/engine/specs/`
- Required fields: `id`, `name`, `description`, `module`, `preconditions`, `steps`, `validators`, `timeouts`, `retry`

## Validation Blocks
- `validators.artifact`: required files, min sizes, JSON field checks
- `validators.kafka`: envelope fields, event sequence, uniqueness, min counts
- `validators.ws`: event sequence, uniqueness, must-before-terminal checks
- `validators.db`: required fields, terminal status policy, cross-layer alignment

## Retry Policy
- `retry.max_retries`: bounded retest attempts
- `retry.stop_on_repeated_failure`: stop when same failure signature repeats

## Specs Generated
- `artifacts/engine/specs/scenario-01-desktop-doc.yaml`
- `artifacts/engine/specs/scenario-02-web-extraction-digikala.yaml`
- `artifacts/engine/specs/scenario-03-resume-upload.yaml`
- `artifacts/engine/specs/scenario-04-mixed-hitl-automation.yaml`
- `artifacts/engine/specs/scenario-05-replay-historical-failures.yaml`
- `artifacts/engine/specs/scenario-06-teacher-under-stress.yaml`
