"""Local-first process defaults for the optional Mem0 runtime."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import MutableMapping


def configure_mem0_environment(
    environ: MutableMapping[str, str] | None = None,
    *,
    runtime_root: Path | None = None,
) -> None:
    """Set privacy-safe defaults before importing Mem0's eager configuration.

    Operators may opt in explicitly via the process environment and configure
    a writable storage directory. Unknown telemetry values fail closed.
    No files or network requests are created by this helper.
    """
    target = os.environ if environ is None else environ
    explicit = target.get("MEM0_TELEMETRY", "").strip().lower()
    target["MEM0_TELEMETRY"] = "true" if explicit in {"true", "1", "yes"} else "false"
    if not target.get("MEM0_DIR", "").strip():
        root = Path.cwd() if runtime_root is None else runtime_root
        target["MEM0_DIR"] = str((root / "data" / "mem0").resolve())
