# Memory Audit

## What was inspected
- `src/aria/core/memory/manager.py`
- `src/aria/core/memory/working.py`
- `src/aria/core/memory/episodic.py`
- `src/aria/core/memory/semantic.py`
- `src/aria/adapters/redis/state_store.py`
- Memory-related unit tests.

## Observed behavior (facts)
- Working memory keys were session-based but not explicitly scoped by tenant/run/agent.
- Semantic memory used shared user scope (`system`) by default.
- Context building pulled multiple tiers but lacked a dedicated deterministic section-budget assembler.
- Working memory clear existed, but explicit run-memory hygiene was not enforced at Brain terminal path.
- Memory item serialization did not carry explicit schema version.

## Risks found
- Cross-tenant/run leakage risk in shared memory namespaces.
- Prompt/context growth risk without deterministic per-section caps.
- Potential memory retention drift when terminal cleanup path is missed.

## Fixes implemented
- Added explicit scope model `src/aria/core/memory/scope.py` (`tenant_id/user_id/run_id/agent_id`, versioned key format).
- Added deterministic context assembler `src/aria/core/memory/context_assembler.py`:
  - Section budgets.
  - Priority pruning.
  - Total-size enforcement with safe termination.
- Updated `src/aria/core/memory/manager.py`:
  - Scoped working/episodic/semantic identifiers.
  - Budgeted context assembly.
  - Compression marker + compact summary for large working context.
  - Scope metadata included in assembled context.
  - `clear_run_memory()` added and used by terminal path.
- Updated `src/aria/core/memory/semantic.py`:
  - Scoped Mem0 user id and scoped artifact directories.
- Updated `src/aria/core/memory/working.py`:
  - JSON-safe deterministic serialization.
  - `schema_version` field for memory items.
- Updated `src/aria/core/brain/graph.py`:
  - Best-effort run-memory cleanup on terminal return paths.

## Tests added
- `tests/unit/core/test_memory_guardrails.py`
  - Context budget upper bound test.
  - Scope key composition and isolation test.
  - JSON-safe/versioned MemoryItem serialization test.
  - Integration-ish run/agent isolation test.

Run:
- `PYTHONPATH=src ./.venv/Scripts/python.exe -m pytest -q tests/unit/core/test_memory_guardrails.py`

## Remaining gaps / next steps
- Semantic scope migration strategy for legacy shared artifacts can be formalized in a dedicated migration task.
- Optional: add explicit TTL policy knobs for all scoped namespaces in central config model.
