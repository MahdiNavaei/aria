# Phase 06 Failure Taxonomy

Supported deterministic codes:
- `PASS`
- `F-WS-DROP`
- `F-WS-DUPE`
- `F-KAFKA-LAG`
- `F-KAFKA-DUPE`
- `F-REDIS-STALE`
- `F-DB-MISMATCH`
- `F-ARTIFACT-MISSING`
- `F-ARTIFACT-INVALID`
- `F-HITL-STUCK`
- `F-TOOL-TIMEOUT`
- `F-LLM-TIMEOUT`
- `F-TEACHER-INCONSISTENT`
- `F-NONDETERMINISM`
- `F-FLAKE`

Mapping implementation: `scripts/engine/triage.py`
