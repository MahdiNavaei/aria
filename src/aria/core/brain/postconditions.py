"""Post-condition checks for Brain task completion."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any, Iterable
import zipfile

from aria.utils.paths import resolve_desktop_path

_KNOWN_ARTIFACT_EXTENSIONS = {
    "csv",
    "docx",
    "json",
    "pdf",
    "txt",
    "xls",
    "xlsx",
}
_ARTIFACT_EXT_PATTERN = r"(?:csv|docx|json|pdf|txt|xlsx|xls)"
_FILE_TOKEN_RE = re.compile(rf"(?P<token>[^\s\"'`]+?\.{_ARTIFACT_EXT_PATTERN})", re.IGNORECASE)
_WINDOWS_ARTIFACT_RE = re.compile(
    rf"(?P<path>[A-Za-z]:[\\/][^\s\"'`]+?\.{_ARTIFACT_EXT_PATTERN})",
    re.IGNORECASE,
)
_QUOTE_RE = re.compile(r"[\"'`“”«»](?P<quoted>.+?)[\"'`“”«»]")


@dataclass(slots=True)
class ArtifactVerificationResult:
    """Result of expected artifact verification."""

    ok: bool
    code: str | None = None
    message: str | None = None
    expected_paths: list[str] = field(default_factory=list)
    missing_paths: list[str] = field(default_factory=list)
    invalid_paths: list[dict[str, str]] = field(default_factory=list)

    def to_error_details(self) -> dict[str, Any]:
        """Serialize failure details for state transport."""
        return {
            "expected_artifacts": list(self.expected_paths),
            "missing_paths": list(self.missing_paths),
            "invalid_paths": list(self.invalid_paths),
        }


def infer_expected_artifacts(goal: str) -> list[str]:
    """Infer expected artifact output paths from a user goal."""
    raw_goal = str(goal or "")
    if not raw_goal:
        return []

    candidates: list[str] = []
    for match in _QUOTE_RE.finditer(raw_goal):
        quoted = match.group("quoted").strip()
        if _looks_like_supported_artifact(quoted):
            candidates.append(quoted)
    for match in _FILE_TOKEN_RE.finditer(raw_goal):
        candidates.append(match.group("token").strip())

    desktop = resolve_desktop_path()
    resolved: list[str] = []
    seen: set[str] = set()
    for token in candidates:
        cleaned = _normalize_artifact_token(token)
        if not cleaned:
            continue
        path = Path(cleaned).expanduser()
        if not path.is_absolute() and path.parent == Path("."):
            path = desktop / path.name
        normalized = str(path)
        if normalized in seen:
            continue
        seen.add(normalized)
        resolved.append(normalized)
    return resolved


def verify_expected_artifacts(expected_artifacts: Iterable[str]) -> ArtifactVerificationResult:
    """Verify that all expected artifacts exist and look valid."""
    expected = [str(item).strip() for item in expected_artifacts if str(item).strip()]
    if not expected:
        return ArtifactVerificationResult(ok=True, expected_paths=[])

    missing_paths: list[str] = []
    invalid_paths: list[dict[str, str]] = []

    for item in expected:
        path = Path(item)
        if not path.exists() or not path.is_file():
            missing_paths.append(str(path))
            continue
        try:
            size = path.stat().st_size
        except OSError:
            missing_paths.append(str(path))
            continue
        if size <= 0:
            invalid_paths.append({"path": str(path), "reason": "empty_file"})
            continue

        suffix = path.suffix.casefold()
        if suffix == ".docx":
            reason = _validate_docx(path)
            if reason:
                invalid_paths.append({"path": str(path), "reason": reason})
        elif suffix in {".xlsx", ".xls"}:
            reason = _validate_xlsx(path)
            if reason:
                invalid_paths.append({"path": str(path), "reason": reason})

    if not missing_paths and not invalid_paths:
        return ArtifactVerificationResult(ok=True, expected_paths=expected)

    parts: list[str] = []
    if missing_paths:
        parts.append(f"missing={missing_paths}")
    if invalid_paths:
        parts.append(f"invalid={invalid_paths}")
    message = "Expected output artifacts were not created or are invalid: " + "; ".join(parts)
    return ArtifactVerificationResult(
        ok=False,
        code="missing_output_artifact",
        message=message,
        expected_paths=expected,
        missing_paths=missing_paths,
        invalid_paths=invalid_paths,
    )


def _normalize_artifact_token(token: str) -> str:
    cleaned = str(token or "").strip()
    win_match = _WINDOWS_ARTIFACT_RE.search(cleaned)
    if win_match:
        cleaned = win_match.group("path").strip()
    while cleaned and cleaned[-1] in {".", ",", ";", ":", "!", "?", ")", "]", "}", "،", "؛"}:
        cleaned = cleaned[:-1].rstrip()
    while cleaned and cleaned[0] in {"(", "[", "{", "\"", "'", "`"}:
        cleaned = cleaned[1:].lstrip()
    return cleaned


def _looks_like_supported_artifact(token: str) -> bool:
    candidate = _normalize_artifact_token(token)
    suffix = Path(candidate).suffix.casefold().lstrip(".")
    return bool(suffix and suffix in _KNOWN_ARTIFACT_EXTENSIONS)


def _validate_docx(path: Path) -> str | None:
    if not zipfile.is_zipfile(path):
        return "invalid_docx_not_zip"
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except OSError:
        return "invalid_docx_open_failed"
    required = {"[Content_Types].xml", "word/document.xml"}
    if not required.issubset(names):
        return "invalid_docx_structure"
    return None


def _validate_xlsx(path: Path) -> str | None:
    if not zipfile.is_zipfile(path):
        return "invalid_xlsx_not_zip"
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
    except OSError:
        return "invalid_xlsx_open_failed"
    if "xl/workbook.xml" not in names:
        return "invalid_xlsx_structure"
    return None
