"""Manage runtime policy wall domain overrides (allow/block lists)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from aria.core.policy_wall.domain_override_store import PolicyWallDomainOverrideStore  # noqa: E402


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage runtime policy wall domain overrides.")
    parser.add_argument("--store", type=Path, default=None, help="Optional override store JSON path")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="Show current allow/block runtime overrides")

    add_allow = sub.add_parser("add-allow", help="Add a domain to runtime allowlist")
    add_allow.add_argument("domain")

    add_block = sub.add_parser("add-block", help="Add a domain to runtime blocklist")
    add_block.add_argument("domain")

    rm_allow = sub.add_parser("remove-allow", help="Remove a domain from runtime allowlist")
    rm_allow.add_argument("domain")

    rm_block = sub.add_parser("remove-block", help="Remove a domain from runtime blocklist")
    rm_block.add_argument("domain")

    return parser


def _print_snapshot(store: PolicyWallDomainOverrideStore) -> None:
    snapshot = store.snapshot()
    payload = {
        "store_path": str(store.path),
        "allow_domains": snapshot.allow_domains,
        "block_domains": snapshot.block_domains,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    store = PolicyWallDomainOverrideStore(path=args.store) if args.store else PolicyWallDomainOverrideStore()

    if args.command == "list":
        _print_snapshot(store)
        return 0

    if args.command == "add-allow":
        changed = store.add_domain_to_allowlist(args.domain, source="cli")
    elif args.command == "add-block":
        changed = store.add_domain_to_blocklist(args.domain, source="cli")
    elif args.command == "remove-allow":
        changed = store.remove_domain_from_allowlist(args.domain, source="cli")
    elif args.command == "remove-block":
        changed = store.remove_domain_from_blocklist(args.domain, source="cli")
    else:
        parser.error(f"Unsupported command: {args.command}")
        return 2

    print(
        json.dumps(
            {
                "command": args.command,
                "domain": str(getattr(args, "domain", "")),
                "changed": bool(changed),
                "store_path": str(store.path),
            },
            ensure_ascii=False,
            indent=2,
        ),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
