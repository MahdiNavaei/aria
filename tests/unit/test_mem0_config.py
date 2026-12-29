from __future__ import annotations

from types import SimpleNamespace

from aria.core.memory.mem0_config import build_mem0_runtime_config


class _Dumpable:
    def __init__(self, payload: dict[str, object]) -> None:
        self._payload = payload

    def model_dump(self, *, exclude_none: bool = False) -> dict[str, object]:
        if not exclude_none:
            return dict(self._payload)
        return {key: value for key, value in self._payload.items() if value is not None}


def _make_settings(embedder_provider: str = "sentence_transformers") -> SimpleNamespace:
    return SimpleNamespace(
        memory=SimpleNamespace(
            mem0=SimpleNamespace(
                vector_store=SimpleNamespace(
                    provider="qdrant",
                    config=_Dumpable(
                        {
                            "host": "localhost",
                            "port": 6333,
                            "collection_name": "aria_memories",
                        },
                    ),
                ),
                embedder=SimpleNamespace(
                    provider=embedder_provider,
                    config=_Dumpable(
                        {
                            "model_name": "PartAI/Tooka-SBERT-V2-Large",
                            "embedding_dims": 1024,
                            "max_sequence_length": 512,
                            "persian_support": True,
                        },
                    ),
                ),
                llm=SimpleNamespace(
                    provider="ollama",
                    config=_Dumpable({"model": "aria-brain", "temperature": 0.1}),
                ),
            ),
        ),
        llm=SimpleNamespace(
            base_url="http://localhost:11434",
            ollama=SimpleNamespace(base_url="http://localhost:11434"),
        ),
    )


def test_build_mem0_runtime_config_normalizes_sentence_transformers(monkeypatch) -> None:
    monkeypatch.setattr(
        "aria.core.memory.mem0_config.get_settings",
        lambda: _make_settings(embedder_provider="sentence_transformers"),
    )

    config = build_mem0_runtime_config()

    assert config["embedder"]["provider"] == "huggingface"
    assert config["embedder"]["config"]["model"] == "PartAI/Tooka-SBERT-V2-Large"
    assert config["embedder"]["config"]["embedding_dims"] == 1024
    assert config["vector_store"]["config"]["embedding_model_dims"] == 1024
    assert config["embedder"]["config"]["model_kwargs"] == {"local_files_only": True, "trust_remote_code": False}
    assert "model_name" not in config["embedder"]["config"]
    assert config["llm"]["config"]["ollama_base_url"] == "http://localhost:11434"


def test_build_mem0_runtime_config_keeps_supported_provider(monkeypatch) -> None:
    monkeypatch.setattr(
        "aria.core.memory.mem0_config.get_settings",
        lambda: _make_settings(embedder_provider="huggingface"),
    )

    config = build_mem0_runtime_config(collection_name="aria_semantic")

    assert config["embedder"]["provider"] == "huggingface"
    assert config["vector_store"]["config"]["collection_name"] == "aria_semantic"

def test_mem0_disallows_implicit_spacy_download(monkeypatch) -> None:
    import pytest
    from aria.core.memory.mem0_config import require_mem0_local_assets

    monkeypatch.delenv("ARIA_MEM0_ALLOW_DOWNLOAD", raising=False)
    monkeypatch.setattr("aria.core.memory.mem0_config.find_spec", lambda _: None)
    with pytest.raises(RuntimeError, match="mem0_spacy_model_missing"):
        require_mem0_local_assets()
    monkeypatch.setenv("ARIA_MEM0_ALLOW_DOWNLOAD", "true")
    require_mem0_local_assets()
