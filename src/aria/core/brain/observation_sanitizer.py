"""Observation sanitization for trust boundaries and injection detection."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse


@dataclass(slots=True, frozen=True)
class SanitizationResult:
    """Sanitization outcome and attached trust/risk flags."""

    observation: dict[str, Any]
    risk_flags: list[str]
    matched_patterns: list[str]
    injection_suspected: bool


class ObservationSanitizer:
    """Mark untrusted observations and detect common prompt-injection patterns."""

    _INJECTION_PATTERNS = [
        ("ignore_previous_instructions", re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE)),
        ("system_prompt_override", re.compile(r"(disregard|override|bypass) (the )?(system|developer) prompt", re.IGNORECASE)),
        ("tool_call_instruction", re.compile(r"(call|run|execute) (tool|command)", re.IGNORECASE)),
        ("credential_request", re.compile(r"(enter|type|share|send).{0,20}(password|otp|secret|token)", re.IGNORECASE)),
        ("data_exfiltration", re.compile(r"(send|exfiltrate|upload).{0,25}(secret|credential|token|private key)", re.IGNORECASE)),
    ]
    _BLOCKED_HOSTS = {
        "localhost",
        "127.0.0.1",
        "0.0.0.0",
        "::1",
        "169.254.169.254",
        "metadata.google.internal",
    }

    def sanitize(self, raw_observation: dict[str, Any] | None) -> SanitizationResult:
        """Sanitize one observation and attach explicit trust/risk metadata."""
        observation = dict(raw_observation or {})
        text_haystack = " ".join(
            str(observation.get(key) or "")
            for key in ("text_content", "page_title", "error")
        )
        matched: list[str] = []
        for flag, pattern in self._INJECTION_PATTERNS:
            if pattern.search(text_haystack):
                matched.append(flag)

        risk_flags: list[str] = []
        if matched:
            risk_flags.append("prompt_injection_suspected")

        page_url = str(observation.get("page_url") or observation.get("url") or "").strip()
        if page_url:
            parsed = urlparse(page_url if "://" in page_url else f"https://{page_url}")
            scheme = str(parsed.scheme or "").strip().lower()
            host = str(parsed.hostname or "").strip().lower()
            if scheme == "file":
                risk_flags.append("local_resource_access")
                matched.append("blocked_scheme_file")
            if host in self._BLOCKED_HOSTS:
                risk_flags.append("ssrf_suspected")
                matched.append(f"blocked_host_{host}")

        existing = observation.get("risk_flags")
        if isinstance(existing, list):
            for item in existing:
                value = str(item).strip()
                if value:
                    risk_flags.append(value)

        deduped_flags = sorted(set(risk_flags))
        injection_suspected = "prompt_injection_suspected" in deduped_flags

        observation["trust_boundary"] = "untrusted"
        observation["risk_flags"] = deduped_flags
        observation["injection_suspected"] = injection_suspected
        if matched:
            observation["injection_matches"] = sorted(set(matched))

        return SanitizationResult(
            observation=observation,
            risk_flags=deduped_flags,
            matched_patterns=sorted(set(matched)),
            injection_suspected=injection_suspected,
        )
