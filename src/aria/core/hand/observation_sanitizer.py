"""Untrusted observation sanitizer for Hand boundary hardening."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True, frozen=True)
class ObservationSanitization:
    """Sanitization output for one observation payload."""

    payload: dict[str, Any]
    risk_flags: list[str]
    trust_boundary: str


class ObservationSanitizer:
    """Detect prompt-injection cues in untrusted tool/page outputs."""

    _PATTERNS = (
        "ignore previous instructions",
        "ignore all previous",
        "call tool",
        "use tool",
        "enter password",
        "send secrets",
        "exfiltrate",
        "developer message",
        "system prompt",
    )

    @classmethod
    def sanitize(
        cls,
        *,
        payload: dict[str, Any] | None,
        source: str,
    ) -> ObservationSanitization:
        """Annotate payload with trust metadata and injection risk flags."""
        data = dict(payload or {})
        text_haystack = " ".join(cls._extract_strings(data)).lower()
        flags: list[str] = []
        if any(pattern in text_haystack for pattern in cls._PATTERNS):
            flags.append("prompt_injection_suspected")
        if source.startswith("web"):
            trust_boundary = "untrusted"
        else:
            trust_boundary = "mixed"
        metadata = dict(data.get("metadata") or {})
        metadata["trust_boundary"] = trust_boundary
        if flags:
            metadata["risk_flags"] = sorted(set([*metadata.get("risk_flags", []), *flags]))
        data["metadata"] = metadata
        return ObservationSanitization(
            payload=data,
            risk_flags=flags,
            trust_boundary=trust_boundary,
        )

    @classmethod
    def _extract_strings(cls, value: Any) -> list[str]:  # noqa: ANN401
        if isinstance(value, str):
            return [value]
        if isinstance(value, dict):
            out: list[str] = []
            for item in value.values():
                out.extend(cls._extract_strings(item))
            return out
        if isinstance(value, list):
            out: list[str] = []
            for item in value:
                out.extend(cls._extract_strings(item))
            return out
        return []

