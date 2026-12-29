#!/usr/bin/env python3
"""Generate Phase-03 safety evidence artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from aria.config import get_settings


def _write_json(path: Path, payload: Any) -> None:  # noqa: ANN401
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate Phase-03 safety artifacts.")
    parser.add_argument("--repo-root", default=".", help="Repository root")
    parser.add_argument(
        "--out-root",
        default="Docs/Persian/QA/report/Phase-03-Safety/artifacts",
        help="Phase-03 artifact root",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo_root).resolve()
    out_root = (repo_root / args.out_root).resolve()
    out_root.mkdir(parents=True, exist_ok=True)

    settings = get_settings()

    _write_json(
        out_root / "hitl/api/hitl_runtime_policy.json",
        {
            "generated_at": _now_iso(),
            "api_hitl_timeout_worker": settings.api.hitl_timeout_worker.model_dump(mode="json"),
            "safety_config": settings.safety.model_dump(mode="json"),
        },
    )

    _write_json(
        out_root / "mcp/commands/sandbox_runtime_policy.json",
        {
            "generated_at": _now_iso(),
            "tooling_execution_sandbox": settings.tooling_execution.sandbox.model_dump(mode="json"),
            "tooling_execution_evidence": settings.tooling_execution.evidence.model_dump(mode="json"),
            "policy_wall": settings.policy_wall.model_dump(mode="json"),
        },
    )

    redis_contract = repo_root / "contracts" / "redis" / "key_taxonomy.yml"
    _write_json(
        out_root / "tenant/evidence/tenant_namespace_contract.json",
        {
            "generated_at": _now_iso(),
            "redis_key_taxonomy_path": str(redis_contract.as_posix()),
            "redis_key_taxonomy_exists": redis_contract.exists(),
            "redis_key_taxonomy_sha256": _sha256(redis_contract) if redis_contract.exists() else "",
        },
    )

    _write_json(
        out_root / "injection/tool/policy_wall_ruleset.json",
        {
            "generated_at": _now_iso(),
            "policy_wall": settings.policy_wall.model_dump(mode="json"),
            "safety": settings.safety.model_dump(mode="json"),
        },
    )

    _write_json(
        out_root / "learning/judge/learning_governance_snapshot.json",
        {
            "generated_at": _now_iso(),
            "learning_artifacts": settings.learning_artifacts.model_dump(mode="json"),
            "teacher_judge": settings.teacher_judge.model_dump(mode="json"),
        },
    )

    threat_model_mermaid = "\n".join(
        [
            "flowchart LR",
            "  User[User/UI] --> API[ARIA API]",
            "  API --> WS[WebSocket Gateway]",
            "  API --> HITL[HITL Routes + Timeout Worker]",
            "  API --> Brain[Brain Planner/Reasoner]",
            "  Brain --> Hand[Hand Executor + Sandbox + Policy Wall]",
            "  Brain --> Eye[Eye/Web Observation]",
            "  Hand --> MCP[MCP Runtime/Sandbox]",
            "  API --> Redis[(Redis State Store)]",
            "  API --> Kafka[(Kafka Event Fabric)]",
            "  Brain --> Learning[Teacher/Judge + Learning Pipeline]",
            "  Learning --> Artifacts[(Learning Artifacts)]",
            "  Eye -->|untrusted content| Brain",
        ],
    )
    _write_text(out_root / "threat-model/trust-boundaries.mmd", threat_model_mermaid)

    _write_json(
        out_root / "threat-model/asset_inventory.json",
        {
            "generated_at": _now_iso(),
            "assets": [
                "tenant-scoped memory and idempotency keys",
                "redis session and hitl states",
                "kafka lifecycle and reliability events",
                "websocket lifecycle frames",
                "learning artifacts and policy patches",
                "mcp/sandbox command surface",
                "runtime traces and correlation identifiers",
            ],
        },
    )
    _write_json(
        out_root / "threat-model/stride_matrix.json",
        {
            "generated_at": _now_iso(),
            "stride": [
                {"category": "spoofing", "surface": "ws/session binding", "severity": "high"},
                {"category": "tampering", "surface": "policy patches", "severity": "high"},
                {"category": "repudiation", "surface": "missing trace ids", "severity": "medium"},
                {"category": "information_disclosure", "surface": "cross-tenant/ws leakage", "severity": "high"},
                {"category": "denial_of_service", "surface": "hitl timeout races", "severity": "high"},
                {"category": "elevation_of_privilege", "surface": "mcp command escalation", "severity": "high"},
            ],
        },
    )

    tracked_files = [
        out_root / "hitl/api/hitl_runtime_policy.json",
        out_root / "mcp/commands/sandbox_runtime_policy.json",
        out_root / "tenant/evidence/tenant_namespace_contract.json",
        out_root / "injection/tool/policy_wall_ruleset.json",
        out_root / "learning/judge/learning_governance_snapshot.json",
        out_root / "threat-model/trust-boundaries.mmd",
        out_root / "threat-model/asset_inventory.json",
        out_root / "threat-model/stride_matrix.json",
    ]
    manifest = {
        "generated_at": _now_iso(),
        "out_root": str(out_root.as_posix()),
        "files": [
            {
                "path": str(path.resolve().relative_to(repo_root).as_posix()),
                "sha256": _sha256(path),
            }
            for path in tracked_files
            if path.exists()
        ],
    }
    _write_json(out_root / "logs/phase03_artifact_manifest.json", manifest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
