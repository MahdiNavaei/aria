"""Detect duplicate YAML mapping keys without accepting last-value-wins parsing."""

# ruff: noqa: T201

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import yaml
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

_PROJECT_YAML_PATTERNS = (
    "config/**/*.yaml",
    "config/**/*.yml",
    "contracts/**/*.yaml",
    "contracts/**/*.yml",
    ".github/**/*.yaml",
    ".github/**/*.yml",
    "*.yaml",
    "*.yml",
)


@dataclass(frozen=True)
class DuplicateKeyFinding:
    """One duplicate YAML mapping key."""

    path: str
    key: str
    first_line: int
    duplicate_line: int


def find_duplicate_keys_text(text: str) -> list[DuplicateKeyFinding]:
    """Return every duplicate mapping key in YAML text."""
    root = yaml.compose(text)
    if root is None:
        return []
    findings: list[DuplicateKeyFinding] = []
    _walk_node(root, path=(), findings=findings)
    return findings


def find_duplicate_keys(path: str | Path) -> list[DuplicateKeyFinding]:
    """Return duplicate mapping keys in a YAML file."""
    return find_duplicate_keys_text(Path(path).read_text(encoding="utf-8"))


def discover_project_yaml_files(repo_root: str | Path) -> list[Path]:
    """Return the deterministic repository YAML file set used by ``--all``."""
    root = Path(repo_root).resolve()
    discovered: dict[str, Path] = {}
    for pattern in _PROJECT_YAML_PATTERNS:
        for path in root.glob(pattern):
            if not path.is_file():
                continue
            discovered[path.resolve().as_posix()] = path.resolve()
    return [discovered[key] for key in sorted(discovered)]


def scan_yaml_files(paths: list[Path]) -> dict[str, list[DuplicateKeyFinding]]:
    """Scan YAML paths and retain only files containing duplicate keys."""
    findings: dict[str, list[DuplicateKeyFinding]] = {}
    for path in paths:
        file_findings = find_duplicate_keys(path)
        if file_findings:
            findings[path.as_posix()] = file_findings
    return findings


def _walk_node(
    node: Node,
    *,
    path: tuple[str, ...],
    findings: list[DuplicateKeyFinding],
) -> None:
    if isinstance(node, MappingNode):
        first_seen: dict[str, int] = {}
        for key_node, value_node in node.value:
            key = _node_key(key_node)
            duplicate_line = key_node.start_mark.line + 1
            if key in first_seen:
                findings.append(
                    DuplicateKeyFinding(
                        path=".".join((*path, key)),
                        key=key,
                        first_line=first_seen[key],
                        duplicate_line=duplicate_line,
                    ),
                )
            else:
                first_seen[key] = duplicate_line
            _walk_node(value_node, path=(*path, key), findings=findings)
        return
    if isinstance(node, SequenceNode):
        for index, item in enumerate(node.value):
            _walk_node(item, path=(*path, f"[{index}]"), findings=findings)


def _node_key(node: Node) -> str:
    if isinstance(node, ScalarNode):
        return str(node.value)
    return f"<{node.id}@{node.start_mark.line + 1}>"


def main() -> int:
    """Run the duplicate-key checker."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--all", action="store_true", dest="scan_all")
    parser.add_argument("--repo-root", type=Path, default=Path())
    parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args()

    paths = [path.resolve() for path in args.paths]
    if args.scan_all:
        paths.extend(discover_project_yaml_files(args.repo_root))
    paths = list({path.as_posix(): path for path in paths}.values())
    paths.sort(key=lambda path: path.as_posix())
    if not paths:
        parser.error("provide at least one YAML path or use --all")

    raw_results = scan_yaml_files(paths)
    results = {
        _display_path(Path(path), args.repo_root): [asdict(item) for item in findings]
        for path, findings in raw_results.items()
    }

    duplicate_count = sum(len(items) for items in results.values())
    payload = {
        "ok": duplicate_count == 0,
        "duplicate_count": duplicate_count,
        "scanned_file_count": len(paths),
        "files": results,
    }
    if args.json_output:
        print(json.dumps(payload, indent=2, sort_keys=True))
    elif duplicate_count:
        print(f"YAML duplicate keys detected: {duplicate_count}")
        for path, items in results.items():
            for item in items:
                print(
                    f"{path}:{item['duplicate_line']} duplicate '{item['path']}' "
                    f"(first at line {item['first_line']})",
                )
    else:
        print("YAML duplicate key check passed.")
    return 0 if duplicate_count == 0 else 1


def _display_path(path: Path, repo_root: Path) -> str:
    root = repo_root.resolve()
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.resolve().as_posix()


if __name__ == "__main__":
    raise SystemExit(main())
