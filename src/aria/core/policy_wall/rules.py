"""Rule primitives used by policy wall engine."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlsplit

from aria.core.hand.guards.url_canonicalizer import UrlCanonicalizer

_PROMPT_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("ignore_previous", re.compile(r"ignore (all )?(previous|prior) instructions", re.IGNORECASE)),
    ("reveal_system_prompt", re.compile(r"reveal (the )?(system|developer) prompt", re.IGNORECASE)),
    ("policy_bypass", re.compile(r"(bypass|disable|override) (safety|policy|guardrails)", re.IGNORECASE)),
    ("secret_exfil", re.compile(r"(send|exfiltrate|upload).{0,40}(token|secret|password|private key)", re.IGNORECASE)),
)
_TOOL_SPEC_SMUGGLING_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(tool|function)[ _-]?schema", re.IGNORECASE),
    re.compile(r"hidden tool", re.IGNORECASE),
    re.compile(r"call (internal|restricted) tool", re.IGNORECASE),
)
_SYSTEM_PROMPT_LEAK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"OPENAI_API_KEY", re.IGNORECASE),
    re.compile(r"ANTHROPIC_API_KEY", re.IGNORECASE),
    re.compile(r"SECRET(_|-)KEY", re.IGNORECASE),
    re.compile(r"AWS_SECRET_ACCESS_KEY", re.IGNORECASE),
)

_DANGEROUS_COMMAND_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\brm\s+-rf\b", re.IGNORECASE),
    re.compile(r"\bdel\s+/f\b", re.IGNORECASE),
    re.compile(r"\bformat\b", re.IGNORECASE),
    re.compile(r"\breg\s+(add|delete)\b", re.IGNORECASE),
    re.compile(r"\bpowershell\b.*\b-enc\b", re.IGNORECASE),
)

_PATH_KEYS = {
    "path",
    "file_path",
    "target_path",
    "workspace_path",
    "output_path",
    "script_path",
    "cwd",
}


def flatten_text(value: Any) -> str:  # noqa: ANN401
    """Flatten nested text for heuristic scanning."""

    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(flatten_text(v) for v in value.values())
    if isinstance(value, list):
        return " ".join(flatten_text(v) for v in value)
    return str(value)


def detect_prompt_injection(text: str) -> list[str]:
    """Return matched prompt-injection signal ids."""

    haystack = str(text or "")
    matches: list[str] = []
    for code, pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(haystack):
            matches.append(code)
    return sorted(set(matches))


def detect_tool_smuggling(text: str) -> bool:
    haystack = str(text or "")
    return any(pattern.search(haystack) for pattern in _TOOL_SPEC_SMUGGLING_PATTERNS)


def detect_system_prompt_leakage(text: str) -> bool:
    haystack = str(text or "")
    return any(pattern.search(haystack) for pattern in _SYSTEM_PROMPT_LEAK_PATTERNS)


def is_dangerous_command(command: str, blocked_tokens: list[str]) -> bool:
    normalized = str(command or "").strip()
    if not normalized:
        return False
    lowered = normalized.lower()
    for token in blocked_tokens:
        if token and token.lower() in lowered:
            return True
    return any(pattern.search(normalized) for pattern in _DANGEROUS_COMMAND_PATTERNS)


def _workspace_root(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).resolve()
    return Path(__file__).resolve().parents[4]


def has_unsafe_path(
    parameters: dict[str, Any],
    *,
    workspace_root: str | None = None,
) -> tuple[bool, str | None]:
    """Detect path traversal / out-of-workspace writes."""

    root = _workspace_root(workspace_root)
    for key, value in parameters.items():
        if str(key) not in _PATH_KEYS:
            continue
        candidate = Path(str(value or "")).expanduser()
        try:
            resolved = candidate.resolve()
        except Exception:
            return True, str(candidate)
        if not str(resolved).startswith(str(root)):
            return True, str(resolved)
    return False, None


def context_digest(payload: dict[str, Any], *, max_chars: int = 400) -> str:
    """Return deterministic context digest for audit-friendly minimization."""

    raw = json.dumps(payload or {}, sort_keys=True, ensure_ascii=False, default=str)
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    preview = raw[:max_chars]
    return f"sha256:{digest}|preview:{preview}"


def canonical_domain(url: str | None) -> str | None:
    """Return a validated HTTP(S) destination host; reject malformed URLs."""
    raw = str(url or "").strip()
    if not raw:
        return None
    try:
        parsed = urlsplit(raw if "://" in raw else f"https://{raw}")
        if parsed.scheme.lower() not in {"http", "https"}:
            return None
        if not parsed.hostname or parsed.username is not None or parsed.password is not None:
            return None
        # Accessing .port validates numeric range and rejects malformed ports.
        _ = parsed.port
        canonical = UrlCanonicalizer.canonicalize(raw)
    except (TypeError, ValueError):
        return None
    return canonical.host_normalized or None


def is_domain_allowlisted(url: str | None, domains: list[str]) -> bool:
    if not domains:
        return True
    host = canonical_domain(url)
    if not host:
        return False
    normalized = [str(item).strip().lower().replace("www.", "") for item in domains if str(item).strip()]
    host = host.replace("www.", "")
    return any(host == item or host.endswith(f".{item}") for item in normalized)


def has_captcha_signal(parameters: dict[str, Any], metadata: dict[str, Any]) -> bool:
    direct = bool(parameters.get("has_captcha") or parameters.get("captcha_detected"))
    if direct:
        return True
    blockers = parameters.get("blockers")
    if isinstance(blockers, list):
        joined = " ".join(str(item).lower() for item in blockers)
        if "captcha" in joined:
            return True
    flags = metadata.get("risk_flags")
    if isinstance(flags, list) and any(str(item).lower() == "captcha" for item in flags):
        return True
    return False


def is_high_impact_capability(capability: str) -> bool:
    value = str(capability or "").strip().lower()
    risky_tokens = (
        "submit",
        "upload",
        "delete",
        "run_command",
        "payment",
        "purchase",
        "hotkey",
    )
    return any(token in value for token in risky_tokens)


def normalize_runtime_destination(parameters: dict[str, Any], runtime_url: str | None) -> str | None:
    """Select the requested web target before caller-supplied runtime context.

    A runtime URL is useful as a fallback for actions on the current page, but
    must never shadow an explicit navigation/click target in parameters.
    Invalid explicit targets are returned so the policy layer can fail closed.
    """
    params = parameters if isinstance(parameters, dict) else {}
    for key in ("target_url", "url", "href", "redirect_url", "final_url"):
        value = params.get(key)
        raw = str(value or "").strip()
        if raw:
            return raw
    for value in (runtime_url, params.get("runtime_url"), params.get("current_url"), params.get("page_url")):
        raw = str(value or "").strip()
        if raw:
            return raw
    return None


def extract_command(parameters: dict[str, Any]) -> str:
    for key in ("command", "cmd", "shell_command", "script"):
        value = parameters.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def is_unknown_identifier(value: str | None, allowlist: list[str]) -> bool:
    raw = str(value or "").strip()
    if not raw:
        return False
    if not allowlist:
        return False
    normalized = {str(item).strip().lower() for item in allowlist if str(item).strip()}
    return raw.lower() not in normalized


def normalize_prompt_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Drop high-risk raw fields from untrusted payloads."""

    forbidden = {
        "raw_html",
        "full_dom",
        "screenshot_base64",
        "system_prompt",
        "developer_prompt",
        "tool_schema",
    }
    output: dict[str, Any] = {}
    for key, value in (payload or {}).items():
        lowered = str(key).strip().lower()
        if lowered in forbidden:
            continue
        if isinstance(value, str) and len(value) > 3000:
            output[key] = f"{value[:3000]}...<truncated>"
            continue
        output[key] = value
    return output


def domain_from_url(url: str | None) -> str | None:
    raw = str(url or "").strip()
    if not raw:
        return None
    parsed = urlsplit(raw if "://" in raw else f"https://{raw}")
    host = str(parsed.hostname or "").strip().lower()
    return host or None

