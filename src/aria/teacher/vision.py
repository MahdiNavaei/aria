"""Vision teacher labeling client (offline supervision only)."""

from __future__ import annotations

import base64
import json
import mimetypes
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from aria.config import get_settings
from aria.config.teacher import TeacherConfig
from aria.utils.logging import get_logger

logger = get_logger(__name__)


class VisionTeacherLabel(BaseModel):
    """One persisted label from the vision teacher."""

    label_id: str = Field(default_factory=lambda: str(uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    trace_id: str | None = None
    image_ref: str
    prompt: str
    output: str
    provider: str
    model: str
    raw_response_ref: str | None = None


def _safe_teacher_config() -> TeacherConfig:
    try:
        raw = get_settings().teacher
        if isinstance(raw, TeacherConfig):
            return raw
        if isinstance(raw, dict):
            return TeacherConfig.model_validate(raw)
        return TeacherConfig()
    except Exception:  # noqa: BLE001
        return TeacherConfig()


def _has_together_key(cfg: TeacherConfig) -> bool:
    return bool(
        (cfg.api_key or "").strip()
        or (os.getenv("TEACHER_API_KEY") or "").strip()
        or (os.getenv("TOGETHER_API_KEY") or "").strip()
    )


class VisionTeacherClient:
    """Generate high-quality labels for Eye training datasets."""

    def __init__(
        self,
        *,
        config: TeacherConfig | None = None,
        provider: str | None = None,
    ) -> None:
        self._cfg = config or _safe_teacher_config()
        self._provider = str(provider or self._cfg.provider or "mock").strip().lower()
        self._model = str(self._cfg.models.vision or self._cfg.model).strip()
        self._labels_path = Path(self._cfg.storage.vision_labels_path)
        self._raw_dir = Path(self._cfg.storage.raw_responses_dir)

    async def label_image(
        self,
        *,
        image_url: str | None = None,
        image_path: str | None = None,
        prompt: str = "Describe useful actionable UI elements and text in this screen.",
        trace_id: str | None = None,
    ) -> VisionTeacherLabel:
        image_ref = image_url or image_path or ""
        if not image_ref:
            raise ValueError("Either image_url or image_path is required for vision teacher.")

        if image_path:
            image_payload = self._file_to_data_url(Path(image_path))
        else:
            image_payload = str(image_url)

        output, raw_ref = await self._call_model(prompt=prompt, image_payload=image_payload)
        label = VisionTeacherLabel(
            trace_id=trace_id,
            image_ref=image_ref,
            prompt=prompt,
            output=output,
            provider=self._provider,
            model=self._model,
            raw_response_ref=raw_ref,
        )
        self._persist_label(label)
        return label

    async def _call_model(self, *, prompt: str, image_payload: str) -> tuple[str, str | None]:
        if self._provider == "together":
            return await self._call_together(prompt=prompt, image_payload=image_payload)
        text = (
            "Mock vision teacher output. Configure teacher.provider=together and "
            "TOGETHER_API_KEY for real labels."
        )
        return text, None

    async def _call_together(self, *, prompt: str, image_payload: str) -> tuple[str, str | None]:
        try:
            from together import Together  # noqa: PLC0415

            api_key = (
                self._cfg.api_key
                or os.getenv("TEACHER_API_KEY")
                or os.getenv("TOGETHER_API_KEY")
            )
            client = Together(api_key=api_key) if api_key else Together()
            response = client.chat.completions.create(
                model=self._model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": image_payload}},
                        ],
                    },
                ],
                temperature=0.2,
                max_tokens=1400,
            )
            choices = getattr(response, "choices", None)
            if not choices:
                raise ValueError("Together vision response has no choices")
            message = getattr(choices[0], "message", None)
            content = getattr(message, "content", None) if message is not None else None
            if isinstance(content, list):
                text = "\n".join(str(item) for item in content)
            else:
                text = str(content or "").strip()
            if not text:
                raise ValueError("Together vision response has empty content")
            raw_ref = self._persist_raw_response(
                payload={
                    "provider": self._provider,
                    "model": self._model,
                    "prompt": prompt,
                    "response": text,
                    "created_at": datetime.now(UTC).isoformat(),
                },
                stage="vision",
            )
            return text, raw_ref
        except ImportError:
            logger.warning("together SDK not installed for vision teacher; using mock output")
            return (
                "Mock vision teacher output. Install together SDK for real labels.",
                None,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("Vision teacher call failed; returning mock output", error=str(exc))
            return (f"Vision teacher failed: {str(exc)[:220]}", None)

    @staticmethod
    def _file_to_data_url(path: Path) -> str:
        if not path.exists():
            raise ValueError(f"Image file not found: {path}")
        mime, _ = mimetypes.guess_type(str(path))
        if not mime:
            mime = "image/png"
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:{mime};base64,{encoded}"

    def _persist_label(self, label: VisionTeacherLabel) -> None:
        try:
            self._labels_path.parent.mkdir(parents=True, exist_ok=True)
            with self._labels_path.open("a", encoding="utf-8") as handle:
                handle.write(label.model_dump_json(ensure_ascii=False) + "\n")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to persist vision teacher label", error=str(exc))

    def _persist_raw_response(self, *, payload: dict[str, Any], stage: str) -> str | None:
        try:
            self._raw_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
            path = self._raw_dir / f"vision-{stage}-{ts}.json"
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            return str(path)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to persist vision teacher raw output", error=str(exc))
            return None


_vision_teacher_client: VisionTeacherClient | None = None


def get_vision_teacher_client() -> VisionTeacherClient:
    global _vision_teacher_client  # noqa: PLW0603
    if _vision_teacher_client is None:
        cfg = _safe_teacher_config()
        provider = str(cfg.provider or "mock").strip().lower()
        if (
            provider == "mock"
            and _has_together_key(cfg)
            and os.getenv("PYTEST_CURRENT_TEST") is None
        ):
            provider = "together"
        _vision_teacher_client = VisionTeacherClient(config=cfg, provider=provider)
    return _vision_teacher_client
