#!/usr/bin/env python3
"""Ensure production-safe default: learning auto-apply disabled."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml


def main() -> int:
    parser = argparse.ArgumentParser(description="Check learning auto-apply production defaults")
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    cfg_path = repo_root / "config" / "learning_artifacts.yaml"
    if not cfg_path.exists():
        payload = {"pass": False, "error": f"missing config: {cfg_path}"}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    section = cfg.get("learning_artifacts") if isinstance(cfg, dict) else {}
    auto_apply = bool(section.get("auto_apply_in_production", True))
    passed = auto_apply is False
    payload = {
        "pass": passed,
        "config": str(cfg_path.relative_to(repo_root)),
        "auto_apply_in_production": auto_apply,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

