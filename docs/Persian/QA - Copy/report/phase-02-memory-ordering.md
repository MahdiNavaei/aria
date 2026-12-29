# Phase 02 - Section 6: Working Memory Ordering Verification

Generated: 2026-02-20

## Required Order
1. Assistant output stored in state (`last_response`)
2. Terminal event emitted (`SESSION_ENDED`)
3. Run working memory cleared
4. Final status persisted in task/session channels

## Verification Outcome
- Order is preserved in verified respond-only and failure paths.
- `SESSION_ENDED` is emitted inside `_consume_graph` before `_cleanup_run_memory()` call in `Brain.run`.
- New regression test confirms cleanup occurs after terminal emit.

## Evidence
- Emit then cleanup path in code:
  - `src/aria/core/brain/graph.py:476` (`SESSION_ENDED` emit)
  - `src/aria/core/brain/graph.py:501` (`clear_run_memory`)
- Ordering test:
  - `tests/unit/core/brain/test_graph_resilience.py:216` (`test_memory_cleanup_happens_after_session_ended`)
- Test log:
  - `Docs/Persian/QA/report/phase-02-test-run-final.txt`

## Partial-State Exposure Check
- No evidence found of memory clear occurring before terminal event emit.
- No response-loss regression detected in websocket lifecycle suites.
