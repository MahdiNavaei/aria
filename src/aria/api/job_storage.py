"""Principal-scoped storage path helpers for job records."""

from __future__ import annotations

import hashlib
from pathlib import Path
import re

_JOB_ID = re.compile(r"^[A-Za-z0-9._-]{1,128}$")


def principal_jobs_dir(root: str | Path, principal_id: str) -> Path:
    """Return a path partitioned by a non-reversible principal key."""
    base = Path(root).expanduser().resolve()
    owner_key = hashlib.sha256(str(principal_id).encode("utf-8")).hexdigest()
    candidate = (base / "by-user" / owner_key).resolve()
    try:
        candidate.relative_to(base)
    except ValueError as exc:
        raise ValueError("Job storage path escapes configured root") from exc
    return candidate


def principal_job_path(root: str | Path, principal_id: str, job_id: str) -> Path | None:
    """Resolve a validated job ID beneath one principal's storage directory."""
    value = str(job_id or "")
    if not _JOB_ID.fullmatch(value):
        return None
    owner_dir = principal_jobs_dir(root, principal_id)
    path = (owner_dir / f"{value}.json").resolve()
    if path.parent != owner_dir:
        return None
    return path
