"""Bound locally persisted records to trusted roots and single path components."""

from __future__ import annotations

import re
from pathlib import Path

_COMPONENT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.@-]{0,254}\Z")
_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def storage_component(value: str) -> str:
    """Reject separators, drive syntax, traversal, control and Windows device names."""
    if (
        not isinstance(value, str)
        or not _COMPONENT.fullmatch(value)
        or value.endswith(".")
        or value.split(".", 1)[0].upper() in _RESERVED
    ):
        raise ValueError("invalid_storage_component")
    return value


def bounded_storage_path(root: Path, *components: str) -> Path:
    """Resolve a path beneath an administrator-configured storage root.

    Existing symbolic links/junctions under the root are rejected, even when
    they point back inside the root, so one record cannot alias another.
    This guards caller-controlled names and existing links; it is not a
    defense against a concurrent privileged local filesystem adversary.
    """
    trusted = root.resolve(strict=False)
    current = trusted
    for component in components:
        current = current / storage_component(component)
        if current.is_symlink() or getattr(current, "is_junction", lambda: False)():
            raise ValueError("storage_symlink_not_allowed")
    resolved = current.resolve(strict=False)
    if not resolved.is_relative_to(trusted):
        raise ValueError("storage_path_outside_root")
    return resolved
