#!/usr/bin/env python3
"""Ensure UI modules do not import forbidden execution layers."""

from __future__ import annotations

import ast
import sys
from pathlib import Path

FORBIDDEN_PREFIXES = (
    "aria.core.hand",
    "aria.adapters",
    "aria.plugins",
    "playwright",
    "pyautogui",
)
IGNORED_PATH_MARKERS = (
    "/src/aria/ui/pages/",
)


def _echo(message: str) -> None:
    sys.stdout.write(f"{message}\n")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _resolve_candidates(args: list[str]) -> list[Path]:
    root = _project_root()
    ui_root = root / "src" / "aria" / "ui"

    if args:
        files: list[Path] = []
        for arg in args:
            p = Path(arg)
            if not p.is_absolute():
                p = root / p
            if p.is_file() and p.suffix == ".py" and ui_root in p.parents:
                files.append(p)
        return sorted(set(files))

    return sorted(ui_root.rglob("*.py"))


def _is_ignored(file_path: Path) -> bool:
    normalized = "/" + "/".join(file_path.parts).lower() + "/"
    return any(marker in normalized for marker in IGNORED_PATH_MARKERS)


def _iter_imports(tree: ast.AST) -> list[tuple[str, int]]:
    imports: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend((item.name, node.lineno) for item in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.append((node.module, node.lineno))
    return imports


def main() -> int:
    """Run the UI import boundary check."""
    files = _resolve_candidates(sys.argv[1:])
    violations: list[str] = []

    for file_path in files:
        if _is_ignored(file_path):
            continue
        try:
            tree = ast.parse(file_path.read_text(encoding="utf-8-sig"), filename=str(file_path))
        except SyntaxError as exc:
            violations.append(f"{file_path}:{exc.lineno} syntax error: {exc.msg}")
            continue

        for module_name, lineno in _iter_imports(tree):
            if module_name.startswith(FORBIDDEN_PREFIXES):
                violations.append(f"{file_path}:{lineno} forbidden import '{module_name}'")

    if violations:
        _echo("[ci] UI import violations detected:")
        for item in violations:
            _echo(f"  - {item}")
        return 1

    _echo("[ci] UI import boundaries are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
