"""Data hygiene and drift gates for QLoRA personalization."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from pydantic import BaseModel, Field

from aria.core.safety.pii_handler import get_pii_handler

_ALLOWED_SIGNAL_TYPES = {
    "preference",
    "style",
    "tone",
    "ui_choice",
    "safe_pattern",
}

_SENSITIVE_HINT_KEYS = {
    "password",
    "token",
    "credential",
    "api_key",
    "secret",
    "email",
    "phone",
    "payment",
    "address",
    "file",
    "content_raw",
}

_SENSITIVE_TEXT_PATTERNS = (
    re.compile(r"\b(?:\+?\d{1,3})?[\s-]?\d{9,11}\b"),
    re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\b(?:token|password|secret|apikey|api_key)\b", re.IGNORECASE),
)


class QLoRADataClass(str):
    """Classification output for personalization signals."""

    PREFERENCE = "preference"
    SENSITIVE = "sensitive"
    UNKNOWN = "unknown"


class HygieneResult(BaseModel):
    """Classification and redaction result."""

    classification: str
    trainable: bool
    redacted_payload: dict[str, Any] = Field(default_factory=dict)
    reasons: list[str] = Field(default_factory=list)


class QLoRADataHygiene:
    """Apply trainability policy and frozen-eval drift gates."""

    def __init__(
        self,
        *,
        version_path: str = "data/qlora/user_versions.json",
        frozen_eval_path: str = "data/qlora/frozen_eval.json",
    ) -> None:
        self._version_path = Path(version_path)
        self._frozen_eval_path = Path(frozen_eval_path)
        self._version_path.parent.mkdir(parents=True, exist_ok=True)
        self._frozen_eval_path.parent.mkdir(parents=True, exist_ok=True)
        self._pii_handler = get_pii_handler()

    def sanitize_signal(self, signal: dict[str, Any]) -> HygieneResult:
        """Classify and redact one personalization signal."""
        payload = dict(signal or {})
        signal_type = str(payload.get("type") or "").strip().lower()
        reasons: list[str] = []

        sensitive = self._has_sensitive_keys(payload)
        sensitive = sensitive or self._has_sensitive_text(payload)
        if sensitive:
            reasons.append("contains_sensitive_content")

        if signal_type in _ALLOWED_SIGNAL_TYPES and not sensitive:
            classification = QLoRADataClass.PREFERENCE
            trainable = True
            reasons.append("allowed_signal_type")
        elif sensitive:
            classification = QLoRADataClass.SENSITIVE
            trainable = False
        else:
            classification = QLoRADataClass.UNKNOWN
            trainable = False
            reasons.append("unsupported_signal_type")

        redacted = self._redact_payload(payload)
        return HygieneResult(
            classification=classification,
            trainable=trainable,
            redacted_payload=redacted,
            reasons=reasons,
        )

    def next_model_version(self, user_id: str) -> str:
        """Increment and persist per-user personalization version."""
        versions = self._load_json_map(self._version_path)
        key = str(user_id or "default")
        current = int(versions.get(key, 0) or 0)
        next_value = current + 1
        versions[key] = next_value
        self._save_json_map(self._version_path, versions)
        return f"v{next_value}"

    def get_frozen_eval(self, user_id: str) -> float | None:
        """Return frozen eval baseline for one user."""
        data = self._load_json_map(self._frozen_eval_path)
        key = str(user_id or "default")
        value = data.get(key)
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def set_frozen_eval(self, user_id: str, score: float) -> None:
        """Persist frozen eval baseline for one user."""
        data = self._load_json_map(self._frozen_eval_path)
        data[str(user_id or "default")] = float(score)
        self._save_json_map(self._frozen_eval_path, data)

    def passes_frozen_eval_gate(
        self,
        *,
        user_id: str,
        candidate_score: float,
        max_regression: float = 0.03,
        baseline_score: float | None = None,
    ) -> tuple[bool, str]:
        """Return whether candidate score passes frozen-eval drift gate."""
        candidate = float(candidate_score)
        baseline = float(baseline_score) if baseline_score is not None else self.get_frozen_eval(user_id)
        if baseline is None:
            self.set_frozen_eval(user_id, candidate)
            return True, "baseline_initialized"
        if candidate < (baseline - float(max_regression)):
            return False, (
                f"frozen_eval_regression: candidate={candidate:.4f}, "
                f"baseline={baseline:.4f}, max_regression={float(max_regression):.4f}"
            )
        return True, "frozen_eval_passed"

    @staticmethod
    def _has_sensitive_keys(payload: dict[str, Any]) -> bool:
        for key in payload:
            normalized = str(key or "").strip().lower()
            if normalized in _SENSITIVE_HINT_KEYS:
                return True
        return False

    def _has_sensitive_text(self, payload: dict[str, Any]) -> bool:
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)
        if self._pii_handler.detect(text):
            return True
        for pattern in _SENSITIVE_TEXT_PATTERNS:
            if pattern.search(text):
                return True
        return False

    def _redact_payload(self, payload: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in payload.items():
            if isinstance(value, str):
                out[key] = self._pii_handler.redact(value)
            elif isinstance(value, dict):
                out[key] = self._redact_payload(value)
            elif isinstance(value, list):
                out[key] = [self._pii_handler.redact(str(item)) if isinstance(item, str) else item for item in value]
            else:
                out[key] = value
        return out

    @staticmethod
    def _load_json_map(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}
        return payload if isinstance(payload, dict) else {}

    @staticmethod
    def _save_json_map(path: Path, payload: dict[str, Any]) -> None:
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True),
            encoding="utf-8",
        )

