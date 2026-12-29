"""Network/text utilities (domain extraction, URL helpers)."""

from __future__ import annotations

import re
from urllib.parse import urlsplit

# NOTE: Keep this module domain-agnostic. Do not add site allowlists here.

_URL_WITH_SCHEME_RE = re.compile(r"\bhttps?://[^\s<>()\"']+", re.IGNORECASE)

# Matches bare domains in free-form text (e.g. "example.com", "www.example.co.uk").
# Intentionally ASCII-focused because many user-entered domains are ASCII, even in
# non-English sentences. IDNs will typically appear as punycode (xn--...).
_BARE_DOMAIN_RE = re.compile(
    r"(?<!@)\b"
    r"(?P<host>(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+(?:[a-zA-Z]{2,63}))"
    r"(?::\d{2,5})?"
    r"\b",
)

_DOMAIN_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.IGNORECASE)
_TLD_RE = re.compile(r"^[a-z]{2,63}$", re.IGNORECASE)

# Common file extensions that frequently appear in user prompts as
# artifact paths (e.g., C:\...\report.xlsx). These must not be treated
# as network TLDs during domain extraction.
_FILE_LIKE_TLDS = {
    "7z",
    "bz2",
    "csv",
    "doc",
    "docx",
    "gz",
    "jpeg",
    "jpg",
    "json",
    "log",
    "md",
    "pdf",
    "png",
    "rar",
    "tar",
    "txt",
    "webp",
    "xls",
    "xlsx",
    "xml",
    "yaml",
    "yml",
    "zip",
}

_TRAILING_PUNCTUATION = ".,;:!?)]}\"'،؛؟»›"


def _strip_trailing_punctuation(value: str) -> str:
    text = (value or "").strip()
    while text and text[-1] in _TRAILING_PUNCTUATION:
        text = text[:-1].rstrip()
    return text


def _normalize_host(host: str) -> str:
    value = (host or "").strip().lower()
    if value.startswith("www."):
        value = value[4:]
    # urlsplit().hostname already strips ports, but callers may pass netlocs.
    if ":" in value:
        value = value.split(":", 1)[0]
    return value


def _is_valid_domain(host: str) -> bool:
    value = _normalize_host(host)
    if not value or "." not in value:
        return False
    if len(value) > 253:
        return False

    labels = value.split(".")
    if len(labels) < 2:
        return False

    tld = labels[-1]
    if not _TLD_RE.match(tld):
        return False
    if tld.casefold() in _FILE_LIKE_TLDS:
        return False

    for label in labels:
        if not label or len(label) > 63:
            return False
        if not _DOMAIN_LABEL_RE.match(label):
            return False
    return True


def extract_domains(text: str) -> list[str]:
    """Extract bare domains mentioned in free-form natural language.

    Supports mixed Persian/English text and domains without a scheme.

    Rules:
    - Accept scheme URLs (http/https) and bare domains.
    - Strip trailing punctuation (including Persian comma).
    - Reject emails (foo@bar.com).
    - Normalize output (lowercase, drop www., drop port).
    """
    raw = str(text or "")
    if not raw.strip():
        return []

    seen: set[str] = set()
    domains: list[str] = []

    for match in _URL_WITH_SCHEME_RE.finditer(raw):
        candidate = _strip_trailing_punctuation(match.group(0))
        try:
            split = urlsplit(candidate)
        except Exception:
            continue
        host = split.hostname or ""
        normalized = _normalize_host(host)
        if not _is_valid_domain(normalized) or normalized in seen:
            continue
        seen.add(normalized)
        domains.append(normalized)

    for match in _BARE_DOMAIN_RE.finditer(raw):
        host = match.group("host") or ""
        host_start = match.start("host")
        if host_start > 0 and raw[host_start - 1] in {"\\", "/"}:
            # Likely a filesystem path segment (e.g., C:\...\name.xlsx).
            continue
        normalized = _normalize_host(host)
        if not _is_valid_domain(normalized) or normalized in seen:
            continue
        seen.add(normalized)
        domains.append(normalized)

    return domains
