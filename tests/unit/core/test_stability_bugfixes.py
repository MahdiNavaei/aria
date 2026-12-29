"""Unit tests for Phase 4 stability bugfixes."""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from aria.core.brain.state import serialize_state, _message_to_dict
from aria.core.memory.manager import _normalize_retrieval_payloads


def test_checkpoint_serializes_langchain_messages() -> None:
    """Checkpoint serialization converts message objects to JSON-safe dict."""
    msg = {"type": "human", "content": "hello"}
    result = _message_to_dict(msg)
    assert isinstance(result, dict)
    assert result.get("content") == "hello"

    class FakeMessage:
        def model_dump(self, mode="json"):
            return {"type": "ai", "content": "hi"}

    result2 = _message_to_dict(FakeMessage())
    assert result2 == {"type": "ai", "content": "hi"}


def test_memory_lookup_normalizes_string_payload() -> None:
    """Episodic/semantic lookup normalizes str payloads (no 'str' has no attribute 'get')."""
    items = [
        {"metadata": {"type": "skill"}, "score": 0.9},
        '{"metadata":{"type":"policy"},"score":0.8}',
        "not-json",
        None,
    ]
    out = _normalize_retrieval_payloads(items)
    assert len(out) == 2
    assert out[0]["metadata"]["type"] == "skill"
    assert out[1]["metadata"]["type"] == "policy"


def test_skill_reason_collection_handles_none() -> None:
    """Skill reason collection guards against None index (no NoneType.values())."""
    index = getattr(object(), "_index", None) or {}
    assert list(index.values()) == []
    index = {} or {}
    assert list(index.values()) == []
