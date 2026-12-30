"""Model loading contract tests; no weight downloads or inference."""
from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest


@pytest.fixture
def stt_module(monkeypatch):
    from aria.core.voice import stt

    monkeypatch.setattr(stt.torch.cuda, "is_available", lambda: False)
    return stt


def test_persian_default_loads_same_immutable_revision_and_safetensors(stt_module, monkeypatch):
    monkeypatch.delenv("ARIA_STT_ALLOW_DOWNLOAD", raising=False)
    transformers = ModuleType("transformers")
    transformers.WhisperProcessor = SimpleNamespace(from_pretrained=Mock())
    transformers.WhisperForConditionalGeneration = SimpleNamespace(from_pretrained=Mock())
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    model = stt_module.PersianSTT(device="cpu")
    model.load()
    model.load()
    kwargs = dict(revision="b84fc89f5d8c6a08acbd0930c74010f8bb555253",
                  local_files_only=True, token=False)
    transformers.WhisperProcessor.from_pretrained.assert_called_once_with(stt_module.PERSIAN_MODEL_ID, **kwargs)
    transformers.WhisperForConditionalGeneration.from_pretrained.assert_called_once_with(
        stt_module.PERSIAN_MODEL_ID, use_safetensors=True, **kwargs
    )


def test_flash_attention_retry_retains_pinning(stt_module, monkeypatch):
    monkeypatch.setenv("ARIA_STT_ALLOW_DOWNLOAD", "true")
    transformers = ModuleType("transformers")
    transformers.WhisperProcessor = SimpleNamespace(from_pretrained=Mock())
    load = Mock(side_effect=[TypeError("unsupported"), Mock()])
    transformers.WhisperForConditionalGeneration = SimpleNamespace(from_pretrained=load)
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    stt_module.PersianSTT(device="cuda").load()
    first, second = [call.kwargs for call in load.call_args_list]
    assert first["attn_implementation"] == "flash_attention_2"
    assert "attn_implementation" not in second
    for args in (first, second):
        assert args["revision"] == stt_module.PERSIAN_MODEL_REVISION
        assert args["local_files_only"] is False
        assert args["use_safetensors"] is True
        assert args["token"] is False


@pytest.mark.parametrize("revision", [None, "main", "v1", "abcde12", "g" * 40])
def test_unpinned_custom_model_rejected(stt_module, revision):
    with pytest.raises(ValueError, match="immutable"):
        stt_module.PersianSTT("org/custom", revision=revision)
    with pytest.raises(ValueError, match="immutable"):
        stt_module.FastPersianSTT("org/custom", revision=revision)


def test_fast_uses_verified_snapshot_and_never_asks_engine_to_download(stt_module, monkeypatch, tmp_path):
    monkeypatch.delenv("ARIA_STT_ALLOW_DOWNLOAD", raising=False)
    (tmp_path / "tokenizer.json").write_text("{}")
    hub = ModuleType("huggingface_hub")
    hub.snapshot_download = Mock(return_value=str(tmp_path))
    fast = ModuleType("faster_whisper")
    fast.WhisperModel = Mock()
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "faster_whisper", fast)
    stt_module.FastPersianSTT().load()
    args = hub.snapshot_download.call_args
    assert args.args == ("Systran/faster-whisper-large-v3",)
    assert args.kwargs["revision"] == "edaa852ec7e145841d8ffdb056a99866b5f0a478"
    assert args.kwargs["local_files_only"] is True
    assert args.kwargs["token"] is False
    assert "tokenizer.json" in args.kwargs["allow_patterns"]
    fast.WhisperModel.assert_called_once_with(str(tmp_path), local_files_only=True, device="cpu", compute_type="int8")


def test_fast_local_model_missing_tokenizer_does_not_initiate_engine(stt_module, monkeypatch, tmp_path):
    fast = ModuleType("faster_whisper")
    fast.WhisperModel = Mock()
    monkeypatch.setitem(sys.modules, "faster_whisper", fast)
    with pytest.raises(ValueError, match="missing tokenizer"):
        stt_module.FastPersianSTT(str(tmp_path)).load()
    fast.WhisperModel.assert_not_called()


def test_explicit_local_persian_model_never_downloads(stt_module, monkeypatch, tmp_path):
    monkeypatch.setenv("ARIA_STT_ALLOW_DOWNLOAD", "1")
    transformers = ModuleType("transformers")
    transformers.WhisperProcessor = SimpleNamespace(from_pretrained=Mock())
    transformers.WhisperForConditionalGeneration = SimpleNamespace(from_pretrained=Mock())
    monkeypatch.setitem(sys.modules, "transformers", transformers)
    stt_module.PersianSTT(str(tmp_path), device="cpu").load()
    assert transformers.WhisperProcessor.from_pretrained.call_args.kwargs["local_files_only"] is True
    assert transformers.WhisperForConditionalGeneration.from_pretrained.call_args.kwargs["local_files_only"] is True
