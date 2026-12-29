# Stability Bugfixes Summary

## 4.1 Checkpoint Serialization

**Error:** SystemMessage / message objects not JSON-safe when saving checkpoint.

**Fix:** Added `_message_to_dict()` helper and extended `serialize_state()` to convert `observations_history` messages to dicts before serialization.

**Test:** `test_checkpoint_serializes_langchain_messages`

## 4.2 Episodic/Semantic Lookup 'str has no attribute get'

**Error:** Retrieval payloads sometimes returned as str; calling `.get()` fails.

**Fix:** Added `_normalize_retrieval_payloads()` in memory manager: if str → json.loads; if dict → ok; else → skip.

**Test:** `test_memory_lookup_normalizes_string_payload`

## 4.3 Skill Reason Collection NoneType.values

**Error:** `index.values()` when `store._load_index()` returns None (index not populated).

**Fix:** Use `index = getattr(store, "_index", None) or {}` after `_load_index()`.

**Test:** `test_skill_reason_collection_handles_none`

## 4.4 WebSocket Send-After-Close

**Error:** Sending after disconnect can raise RuntimeError.

**Fix:** Guard `_safe_send`: check `websocket in active_connections` before send; catch `ConnectionResetError`; call `disconnect()` on failure.

**Test:** Integration test in `tests/integration/test_websocket.py` (disconnect doesn't crash sender)

## 4.5 Playwright TargetClosedError

**Error:** Screenshot crashes when browser target is closed.

**Fix:** In `capture_browser()`, catch TargetClosedError, log, raise controlled `RuntimeError`. Callers (e.g. `_capture_failure_screenshot`) already catch and return None.

**Test:** Adapter test that TargetClosedError yields controlled failure (no crash)
