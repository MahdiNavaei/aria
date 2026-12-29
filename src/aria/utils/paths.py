"""Path helpers for runtime artifacts (reports, Desktop resolution, hashing)."""

from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path


def resolve_desktop_path() -> Path:
    """Resolve the user's Desktop directory robustly (Windows/macOS/Linux)."""
    home = Path.home()
    candidates: list[Path] = []

    if sys.platform.startswith("win"):
        userprofile = Path(os.getenv("USERPROFILE", "") or str(home))
        # OneDrive-backed desktops are common on Windows.
        onedrive = os.getenv("OneDrive") or os.getenv("OneDriveConsumer") or os.getenv("OneDriveCommercial")
        if onedrive:
            candidates.append(Path(onedrive) / "Desktop")
        candidates.append(userprofile / "Desktop")

    candidates.append(home / "Desktop")

    for candidate in candidates:
        try:
            if candidate.exists() and candidate.is_dir():
                return candidate
        except OSError:
            continue

    # Fallback: create ~/Desktop if possible.
    fallback = home / "Desktop"
    try:
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback
    except OSError:
        return home


def sha256_file(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def next_run_output_dir(*, reports_root: Path, domain_base: str) -> Path:
    """Pick a run output directory like reports/scenario_outputs_runXX_<domain_base>/."""
    reports_root.mkdir(parents=True, exist_ok=True)
    base = re.sub(r"[^a-zA-Z0-9_-]+", "_", (domain_base or "generic")).strip("_") or "generic"
    prefix = "scenario_outputs_run"
    pattern = re.compile(rf"^{re.escape(prefix)}(?P<num>\d+)_")
    max_num = 0
    for entry in reports_root.iterdir():
        if not entry.is_dir():
            continue
        name = entry.name
        if not name.endswith(f"_{base}"):
            continue
        m = pattern.match(name)
        if not m:
            continue
        try:
            max_num = max(max_num, int(m.group("num")))
        except ValueError:
            continue
    next_num = max_num + 1
    return reports_root / f"{prefix}{next_num:02d}_{base}"
