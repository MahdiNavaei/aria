"""Persian Speech-to-Text using whisper-persian-v4.

This model is safetensors-based and works with transformers (not Ollama).

Optimizations:
- GPU acceleration (CUDA)
- FP16 precision for 2x faster inference
- BetterTransformer for optimized attention
- Batch decoding
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path

import torch

logger = logging.getLogger(__name__)

# Whisper sample rate requirement
WHISPER_SAMPLE_RATE = 16000
PERSIAN_MODEL_ID = "nezamisafa/whisper-persian-v4"
PERSIAN_MODEL_REVISION = "b84fc89f5d8c6a08acbd0930c74010f8bb555253"
FAST_MODEL_ID = "Systran/faster-whisper-large-v3"
FAST_MODEL_REVISION = "edaa852ec7e145841d8ffdb056a99866b5f0a478"


def _model_source(
    model_name: str, revision: str | None, defaults: dict[str, str]
) -> tuple[str, str | None]:
    """Accept an explicitly local directory or a full immutable Hub revision."""
    if Path(model_name).is_dir():
        return str(Path(model_name).resolve()), None
    pin = revision or defaults.get(model_name)
    if not pin or not re.fullmatch(r"[a-fA-F0-9]{40}", pin):
        raise ValueError("Remote STT models require a full immutable model revision")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", model_name):
        raise ValueError("Remote STT model requires an explicit namespace/repository")
    return model_name, pin.lower()


def _allow_model_download() -> bool:
    """Offline by default; an operator must opt in to remote model acquisition."""
    return os.environ.get("ARIA_STT_ALLOW_DOWNLOAD", "").lower() in {"1", "true", "yes"}


class PersianSTT:
    """Persian Speech-to-Text engine using whisper-persian-v4.
    
    Optimizations applied:
    - CUDA acceleration when available
    - FP16 precision (2x faster on GPU)
    - Flash attention if available
    - Optimized generation parameters
    """

    def __init__(
        self,
        model_name: str = PERSIAN_MODEL_ID,
        device: str | None = None,
        *,
        revision: str | None = None,
        use_fp16: bool = True,
        use_flash_attention: bool = True,
    ) -> None:
        """Initialize the Persian STT engine.

        Args:
            model_name: Pinned Hugging Face model ID or an explicit local directory.
            revision: Full model commit hash for non-default Hub repositories.
            device: Device to use (cuda/cpu).
            use_fp16: Use FP16 precision on CUDA.
            use_flash_attention: Use Flash Attention 2 if available.

        """
        self.model_name, self.revision = _model_source(
            model_name, revision, {PERSIAN_MODEL_ID: PERSIAN_MODEL_REVISION}
        )
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.use_fp16 = use_fp16 and self.device == "cuda"
        self.use_flash_attention = use_flash_attention and self.device == "cuda"

        self._processor = None
        self._model = None
        self._loaded = False

    def load(self) -> None:
        """Load model into memory (lazy loading) with optimizations."""
        if self._loaded:
            return

        logger.info("Loading STT model", extra={"model": self.model_name, "device": self.device})

        from transformers import (  # noqa: PLC0415
            WhisperForConditionalGeneration,
            WhisperProcessor,
        )

        local_only = self.revision is None or not _allow_model_download()
        self._processor = WhisperProcessor.from_pretrained(
            self.model_name,
            revision=self.revision,
            local_files_only=local_only,
            token=False,
        )
        
        # Load with optimizations
        model_kwargs: dict[str, object] = {}
        if self.use_flash_attention:
            model_kwargs["attn_implementation"] = "flash_attention_2"
        
        if self.use_fp16 and self.device == "cuda":
            model_kwargs["torch_dtype"] = torch.float16

        try:
            self._model = WhisperForConditionalGeneration.from_pretrained(
                self.model_name,
                revision=self.revision,
                local_files_only=local_only,
                token=False,
                use_safetensors=True,
                **model_kwargs,
            )
        except TypeError as exc:
            if "attn_implementation" in model_kwargs:
                logger.warning(
                    "Flash attention not supported for STT model; retrying without it",
                    extra={"model": self.model_name, "error": str(exc)},
                )
                model_kwargs.pop("attn_implementation", None)
                self._model = WhisperForConditionalGeneration.from_pretrained(
                    self.model_name,
                    revision=self.revision,
                    local_files_only=local_only,
                    token=False,
                    use_safetensors=True,
                    **model_kwargs,
                )
            else:
                raise

        if self.device == "cuda":
            self._model = self._model.to("cuda")
        
        # Try to use BetterTransformer for faster inference
        try:
            self._model = self._model.to_bettertransformer()
            logger.info("BetterTransformer enabled for STT")
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "BetterTransformer unavailable for STT model",
                extra={"model": self.model_name, "error": str(exc)},
            )

        self._loaded = True
        logger.info("STT model loaded successfully")

    def unload(self) -> None:
        """Unload model to free memory."""
        self._model = None
        self._processor = None
        self._loaded = False

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def transcribe(
        self,
        audio_path: str | Path,
        *,
        language: str = "persian",
        return_timestamps: bool = False,
    ) -> str:
        """Transcribe an audio file to Persian text."""
        self.load()

        import librosa  # noqa: PLC0415

        audio, _ = librosa.load(str(audio_path), sr=WHISPER_SAMPLE_RATE)

        inputs = self._processor(
            audio,
            sampling_rate=WHISPER_SAMPLE_RATE,
            return_tensors="pt",
        )

        if self.device == "cuda":
            inputs = inputs.to("cuda")

        with torch.no_grad():
            generated_ids = self._model.generate(
                inputs["input_features"],
                language=language,
                return_timestamps=return_timestamps,
            )

        transcription = self._processor.batch_decode(
            generated_ids,
            skip_special_tokens=True,
        )[0]

        return transcription.strip()

    def transcribe_stream(
        self,
        audio_data: bytes,
        *,
        sample_rate: int = WHISPER_SAMPLE_RATE,
    ) -> str:
        """Transcribe raw audio bytes for streaming use-cases."""
        self.load()

        import librosa  # noqa: PLC0415
        import numpy as np  # noqa: PLC0415

        audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

        if sample_rate != WHISPER_SAMPLE_RATE:
            audio = librosa.resample(audio, orig_sr=sample_rate, target_sr=WHISPER_SAMPLE_RATE)

        inputs = self._processor(
            audio,
            sampling_rate=WHISPER_SAMPLE_RATE,
            return_tensors="pt",
        )

        if self.device == "cuda":
            inputs = inputs.to("cuda")

        with torch.no_grad():
            generated_ids = self._model.generate(inputs["input_features"])

        return self._processor.batch_decode(
            generated_ids,
            skip_special_tokens=True,
        )[0].strip()


_stt_instance: PersianSTT | None = None


def get_stt() -> PersianSTT:
    """Return singleton STT instance."""
    global _stt_instance  # noqa: PLW0603
    if _stt_instance is None:
        _stt_instance = PersianSTT()
    return _stt_instance


class FastPersianSTT:
    """Alternative STT using faster-whisper for speed."""

    def __init__(self, model_size: str = "large-v3", *, revision: str | None = None) -> None:
        """Initialize with the specified model size.

        Args:
            model_size: Default large-v3 alias, a local CTranslate2 directory, or Hub repository.
            revision: Full immutable commit for a non-default Hub repository.

        """
        source = FAST_MODEL_ID if model_size == "large-v3" else model_size
        self.model_size, self.revision = _model_source(
            source, revision, {FAST_MODEL_ID: FAST_MODEL_REVISION}
        )
        self._model = None

    def load(self) -> None:
        """Load the faster-whisper model."""
        if self._model is None:
            from faster_whisper import WhisperModel  # noqa: PLC0415

            local_path = self.model_size
            if self.revision is not None:
                from huggingface_hub import snapshot_download  # noqa: PLC0415

                local_path = snapshot_download(
                    self.model_size,
                    revision=self.revision,
                    local_files_only=not _allow_model_download(),
                    token=False,
                    allow_patterns=[
                        "config.json", "preprocessor_config.json", "model.bin",
                        "tokenizer.json", "vocabulary.*",
                    ],
                )
            # Older faster-whisper versions fall back to a Hub tokenizer if this is missing.
            if not (Path(local_path) / "tokenizer.json").is_file():
                raise ValueError("STT model directory is missing tokenizer.json")
            self._model = WhisperModel(
                local_path,
                local_files_only=True,
                device="cuda" if torch.cuda.is_available() else "cpu",
                compute_type="float16" if torch.cuda.is_available() else "int8",
            )

    def transcribe(self, audio_path: str | Path) -> str:
        """Transcribe an audio file to Persian text."""
        self.load()
        segments, _info = self._model.transcribe(str(audio_path), language="fa")
        return " ".join(segment.text for segment in segments)
