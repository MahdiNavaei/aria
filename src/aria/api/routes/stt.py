"""Speech-to-text API routes."""

from __future__ import annotations

import asyncio
import os
import tempfile
import time
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from aria.utils.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


class STTResponse(BaseModel):
    """Speech-to-text response payload."""

    text: str
    language: str
    engine: str
    duration_ms: int


@router.post("/stt/transcribe", response_model=STTResponse)
async def transcribe_audio(
    file: UploadFile = File(...),
    language: str = "fa",
    engine: str = "fast",
) -> STTResponse:
    """Transcribe uploaded audio file to text."""
    suffix = Path(file.filename or "audio.webm").suffix or ".webm"

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    started = time.perf_counter()
    selected_engine = "fast" if engine.strip().lower() != "base" else "base"

    try:
        if selected_engine == "fast":
            from aria.core.voice.stt import FastPersianSTT  # noqa: PLC0415

            stt = FastPersianSTT()
            text = await asyncio.to_thread(stt.transcribe, tmp_path)
        else:
            from aria.core.voice.stt import get_stt  # noqa: PLC0415

            stt = get_stt()
            text = await asyncio.to_thread(stt.transcribe, tmp_path, language=language)

        transcript = (text or "").strip()
        if not transcript:
            raise HTTPException(status_code=422, detail="No speech recognized")

        elapsed_ms = int((time.perf_counter() - started) * 1000)
        return STTResponse(
            text=transcript,
            language=language,
            engine=selected_engine,
            duration_ms=elapsed_ms,
        )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.warning("STT transcription failed", error=str(exc), engine=selected_engine)
        raise HTTPException(status_code=500, detail=f"STT failed: {exc}") from exc
    finally:
        try:
            await file.close()
        except Exception as exc:  # noqa: BLE001
            logger.debug("Failed to close uploaded audio file handle", path=tmp_path, error=str(exc))
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            logger.debug("Temporary audio file already removed", path=tmp_path)
