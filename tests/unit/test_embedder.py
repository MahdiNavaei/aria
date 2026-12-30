"""Tests for PersianEmbedder."""

from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_sentence_transformer():
    """Mock SentenceTransformer to avoid model loading."""
    import numpy as np

    mock_model = MagicMock()
    mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3], [0.4, 0.5, 0.6]])
    mock_model.half.return_value = mock_model

    fake_sentence_transformers = types.ModuleType("sentence_transformers")
    fake_sentence_transformers.SentenceTransformer = MagicMock(return_value=mock_model)

    fake_sentence_transformers_util = types.ModuleType("sentence_transformers.util")
    fake_sentence_transformers_util.cos_sim = MagicMock(return_value=np.array([[0.85]]))

    with patch.dict(
        sys.modules,
        {
            "sentence_transformers": fake_sentence_transformers,
            "sentence_transformers.util": fake_sentence_transformers_util,
        },
    ):
        yield mock_model


def test_embedder_singleton():
    """get_embedder returns same instance."""
    from aria.core.memory.embedder import get_embedder

    e1 = get_embedder()
    e2 = get_embedder()
    assert e1 is e2


def test_embed_single_returns_list(mock_sentence_transformer):
    """embed_single returns list[float]."""
    from aria.core.memory.embedder import PersianEmbedder

    embedder = PersianEmbedder.__new__(PersianEmbedder)
    embedder.model_name = "test"
    embedder.fallback_model = "test"
    embedder.use_fp16 = False
    embedder._model = mock_sentence_transformer
    embedder._loaded = True
    embedder._cache = {}

    result = embedder.embed_single("hello world")
    assert isinstance(result, list)
    assert len(result) == 3
    assert all(isinstance(v, float) for v in result)


def test_embed_single_uses_cache(mock_sentence_transformer):
    """Second call with same text should use cache."""
    from aria.core.memory.embedder import PersianEmbedder

    embedder = PersianEmbedder.__new__(PersianEmbedder)
    embedder.model_name = "test"
    embedder.fallback_model = "test"
    embedder.use_fp16 = False
    embedder._model = mock_sentence_transformer
    embedder._loaded = True
    embedder._cache = {}

    r1 = embedder.embed_single("hello world")
    call_count_1 = mock_sentence_transformer.encode.call_count
    assert len(next(iter(embedder._cache))) == 64

    r2 = embedder.embed_single("hello world")
    call_count_2 = mock_sentence_transformer.encode.call_count

    assert r1 == r2
    assert call_count_2 == call_count_1  # No additional encode call


def test_similarity_returns_float(mock_sentence_transformer):
    """similarity returns a float between -1 and 1."""
    import numpy as np
    from unittest.mock import patch as mock_patch

    from aria.core.memory.embedder import PersianEmbedder

    embedder = PersianEmbedder.__new__(PersianEmbedder)
    embedder.model_name = "test"
    embedder.fallback_model = "test"
    embedder.use_fp16 = False
    embedder._model = mock_sentence_transformer
    embedder._loaded = True
    embedder._cache = {}

    with mock_patch("sentence_transformers.util.cos_sim", return_value=np.array([[0.85]])):
        score = embedder.similarity("hello", "world")
        assert isinstance(score, float)
        assert -1.0 <= score <= 1.0
