# Ollama ChatResponse Compatibility Fix

## Root Cause

The `ollama` Python client was updated to return typed `ChatResponse` objects instead of plain dicts. The code in `src/aria/core/llm/ollama.py` (`_generate_for_model`) used:

```python
if not isinstance(response, dict):
    raise OllamaResponseError("Ollama chat response payload is not an object")
```

This caused `OllamaResponseError: "Ollama chat response payload is not an object"` when the client returned a `ChatResponse` with `response.message.content` containing a JSON string (e.g. `{"task_class":"windows","reason":"..."}`).

## Supported Response Formats

The fix introduces `_normalize_chat_response(response)` which accepts:

| Format | Description |
|--------|-------------|
| **dict** | Legacy format: `{"message": {"content": "..."}, "eval_count": N, "done_reason": "..."}` |
| **ChatResponse / pydantic-like** | New format: object with `model_dump()` or `dict()`, or `response.message.content` |
| **plain string** | Rare: wrapped as `{"message": {"content": text}, "eval_count": 0, "done_reason": "stop"}` |

Normalization order:
1. If `response` is `dict` → return as-is
2. If `response` is `str` → wrap in minimal dict
3. If object has `model_dump()` → use result (Pydantic v2)
4. If object has `dict()` → use result (Pydantic v1)
5. If object has `message.content` → build dict from attributes
6. Otherwise → raise `OllamaResponseError` with type name

## How to Verify

Run the Ollama unit tests:

```bash
# With project venv
.\.venv\Scripts\python.exe -m pytest tests/unit/test_ollama_response_parsing.py tests/unit/test_ollama_client_fallback.py -v

# Or with uv
uv run pytest tests/unit/test_ollama_response_parsing.py tests/unit/test_ollama_client_fallback.py -v
```

Expected: all 13 tests pass.

## Files Changed

- `src/aria/core/llm/ollama.py`: Added `_normalize_chat_response()`, updated `_generate_for_model`, relaxed `_parse_chat_response` for non-string content
- `tests/unit/test_ollama_response_parsing.py`: New tests for dict, ChatResponse, plain string, model_dump, missing message, and full generate flow
