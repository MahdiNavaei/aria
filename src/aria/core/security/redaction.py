"""Shared redaction gate for events, logs, and model-bound payloads."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from pydantic import BaseModel, Field


class RedactionFailure(RuntimeError):
    """Raised when redaction cannot safely complete."""


class RedactionResult(BaseModel):
    """Redaction output and metadata."""

    payload: dict[str, Any]
    redacted_fields: list[str] = Field(default_factory=list)
    sensitive_hits: int = 0


class SharedRedactor:
    """Deterministic redaction for secrets/PII with fail-closed support."""

    _SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
        ("api_key", re.compile(r"(?i)\b(api[_-]?key|secret|token|password)\b\s*[:=]\s*\S+")),
        ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
        ("phone", re.compile(r"\b(?:\+?\d{1,3}[ -]?)?(?:\d[ -]?){9,12}\b")),
        ("bearer", re.compile(r"(?i)bearer\s+[A-Za-z0-9._-]{8,}")),
        ("private_key", re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    )

    _FORBIDDEN_RAW_KEYS = {
        "raw_html",
        "raw_text",
        "full_dom",
        "screenshot_base64",
        "password",
        "token",
        "secret",
        "api_key",
    }

    def redact_text(self, value: str) -> tuple[str, int]:
        text = str(value or "")
        hits = 0
        for _, pattern in self._SENSITIVE_PATTERNS:
            text, count = pattern.subn("[REDACTED]", text)
            hits += count
        return text, hits

    def redact_payload(self, payload: dict[str, Any] | None, *, fail_closed: bool = True) -> RedactionResult:
        try:
            redacted_fields: list[str] = []
            sensitive_hits = 0

            def _walk(value: Any, path: str) -> Any:  # noqa: ANN401
                nonlocal sensitive_hits
                if isinstance(value, dict):
                    output: dict[str, Any] = {}
                    for key, item in value.items():
                        key_str = str(key)
                        lowered = key_str.strip().lower()
                        next_path = f"{path}.{key_str}" if path else key_str
                        if lowered in self._FORBIDDEN_RAW_KEYS:
                            redacted_fields.append(next_path)
                            digest = hashlib.sha256(str(item).encode("utf-8")).hexdigest()[:12]
                            output[f"redacted_{key_str}"] = f"[REDACTED_FIELD:{lowered}:digest:{digest}]"
                            sensitive_hits += 1
                            continue
                        output[key_str] = _walk(item, next_path)
                    return output
                if isinstance(value, list):
                    return [_walk(item, f"{path}[{idx}]") for idx, item in enumerate(value)]
                if isinstance(value, str):
                    text, hits = self.redact_text(value)
                    if hits:
                        redacted_fields.append(path)
                        sensitive_hits += hits
                    return text
                return value

            normalized = _walk(dict(payload or {}), "")
            # Fail-closed if payload cannot be serialized after redaction.
            json.dumps(normalized, ensure_ascii=False, default=str)
            return RedactionResult(
                payload=normalized,
                redacted_fields=sorted(set(filter(None, redacted_fields))),
                sensitive_hits=sensitive_hits,
            )
        except Exception as exc:  # noqa: BLE001
            if fail_closed:
                raise RedactionFailure(f"Redaction failed: {exc}") from exc
            return RedactionResult(payload=dict(payload or {}), redacted_fields=[], sensitive_hits=0)

    def contains_sensitive(self, payload: dict[str, Any] | None) -> bool:
        raw = json.dumps(payload or {}, ensure_ascii=False, default=str)
        for _, pattern in self._SENSITIVE_PATTERNS:
            if pattern.search(raw):
                return True
        return False


_REDACTOR: SharedRedactor | None = None


def get_shared_redactor() -> SharedRedactor:
    """Return singleton shared redactor."""

    global _REDACTOR  # noqa: PLW0603
    if _REDACTOR is None:
        _REDACTOR = SharedRedactor()
    return _REDACTOR

