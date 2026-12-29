#!/usr/bin/env python3
"""Phase8 observability/ops readiness gate orchestrator."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

import yaml


REQUIRED_FILES = [
    "Docs/observability/telemetry-contract.md",
    "Docs/observability/dashboards.md",
    "Docs/ops/slo.md",
    "Docs/ops/alerting.md",
    "Docs/ops/run-debugging-playbook.md",
    "Docs/ops/quarantine-and-replay.md",
    "Docs/ops/incident-template.md",
    "Docs/ops/soak-plan.md",
    "observability/alerts/phase8_alerts.yml",
    "observability/soak/soak_report.schema.json",
    "observability/soak/soak_report.sample.json",
]

REQUIRED_DASHBOARDS = [
    "observability/dashboards/aria-overview-golden-signals.json",
    "observability/dashboards/aria-kafka-health.json",
    "observability/dashboards/aria-redis-hitl-health.json",
    "observability/dashboards/aria-reliability-replay-quarantine.json",
    "observability/dashboards/aria-teacher-judge-observability.json",
    "observability/dashboards/aria-tool-adapter-sandbox.json",
]

REQUIRED_SLO_TOKENS = [
    "Run Start Success",
    "Run Completion Success",
    "User-Visible Latency",
    "Golden Path",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_json(cmd: list[str], cwd: Path) -> tuple[bool, dict[str, Any]]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    payload: dict[str, Any] = {}
    out = proc.stdout.strip()
    if out.startswith("{"):
        try:
            payload = json.loads(out)
        except json.JSONDecodeError:
            payload = {}
    return proc.returncode == 0, {
        "command": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "payload": payload,
        "pass": proc.returncode == 0 and bool(payload.get("pass", proc.returncode == 0)),
    }


def _validate_dashboards(repo_root: Path) -> tuple[bool, dict[str, Any]]:
    errors: list[str] = []
    checksums: dict[str, str] = {}
    parsed: list[dict[str, Any]] = []
    for rel in REQUIRED_DASHBOARDS:
        path = repo_root / rel
        if not path.exists():
            errors.append(f"missing_dashboard:{rel}")
            continue
        checksums[rel] = _sha256(path)
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"invalid_dashboard_json:{rel}:{exc}")
            continue
        title = str(payload.get("title") or "").strip()
        panels = payload.get("panels")
        if not title:
            errors.append(f"dashboard_missing_title:{rel}")
        if not isinstance(panels, list) or len(panels) < 3:
            errors.append(f"dashboard_missing_panels:{rel}")
        parsed.append({"path": rel, "title": title, "panel_count": len(panels) if isinstance(panels, list) else 0})
    return len(errors) == 0, {"errors": errors, "checksums": checksums, "dashboards": parsed}


def _validate_alerts(repo_root: Path) -> tuple[bool, dict[str, Any]]:
    path = repo_root / "observability/alerts/phase8_alerts.yml"
    errors: list[str] = []
    alert_rows: list[dict[str, Any]] = []
    if not path.exists():
        return False, {"errors": ["missing_alert_rules"], "alerts": []}
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        return False, {"errors": [f"invalid_yaml:{exc}"], "alerts": []}

    groups = payload.get("groups")
    if not isinstance(groups, list) or not groups:
        errors.append("alert_groups_missing")
        return False, {"errors": errors, "alerts": []}

    for group in groups:
        rules = group.get("rules") if isinstance(group, dict) else None
        if not isinstance(rules, list):
            continue
        for rule in rules:
            if not isinstance(rule, dict):
                continue
            name = str(rule.get("alert") or "")
            expr = str(rule.get("expr") or "").strip()
            labels = rule.get("labels") if isinstance(rule.get("labels"), dict) else {}
            annotations = rule.get("annotations") if isinstance(rule.get("annotations"), dict) else {}
            severity = str(labels.get("severity") or "").strip()
            runbook = str(annotations.get("runbook") or "").strip()
            dashboard = str(annotations.get("dashboard") or "").strip()
            summary = str(annotations.get("summary") or "").strip()
            description = str(annotations.get("description") or "").strip()

            if not name:
                errors.append("alert_name_missing")
            if not expr:
                errors.append(f"alert_expr_missing:{name}")
            if severity not in {"page", "ticket"}:
                errors.append(f"alert_severity_invalid:{name}:{severity}")
            if not runbook:
                errors.append(f"alert_runbook_missing:{name}")
            if not dashboard:
                errors.append(f"alert_dashboard_missing:{name}")
            if not summary:
                errors.append(f"alert_summary_missing:{name}")
            if not description:
                errors.append(f"alert_description_missing:{name}")
            if runbook:
                rb_path = repo_root / runbook
                if not rb_path.exists():
                    errors.append(f"alert_runbook_path_missing:{name}:{runbook}")

            alert_rows.append(
                {
                    "alert": name,
                    "severity": severity,
                    "dashboard": dashboard,
                    "runbook": runbook,
                },
            )

    return len(errors) == 0, {"errors": errors, "alerts": alert_rows, "checks": len(alert_rows)}


def _validate_slo(repo_root: Path) -> tuple[bool, dict[str, Any]]:
    path = repo_root / "Docs/ops/slo.md"
    errors: list[str] = []
    if not path.exists():
        return False, {"errors": ["missing_slo_doc"]}
    text = path.read_text(encoding="utf-8")
    for token in REQUIRED_SLO_TOKENS:
        if token not in text:
            errors.append(f"missing_slo_token:{token}")
    return len(errors) == 0, {"errors": errors}


def _validate_soak(repo_root: Path) -> tuple[bool, dict[str, Any]]:
    schema_path = repo_root / "observability/soak/soak_report.schema.json"
    sample_path = repo_root / "observability/soak/soak_report.sample.json"
    errors: list[str] = []
    if not schema_path.exists() or not sample_path.exists():
        return False, {"errors": ["missing_soak_schema_or_sample"]}
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    sample = json.loads(sample_path.read_text(encoding="utf-8"))
    required_top = schema.get("required") if isinstance(schema.get("required"), list) else []
    for key in required_top:
        if key not in sample:
            errors.append(f"soak_sample_missing_required:{key}")
    metrics_req = (
        schema.get("properties", {})
        .get("metrics", {})
        .get("required", [])
    )
    sample_metrics = sample.get("metrics") if isinstance(sample.get("metrics"), dict) else {}
    for key in metrics_req:
        if key not in sample_metrics:
            errors.append(f"soak_sample_metrics_missing:{key}")
    return len(errors) == 0, {"errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Check Phase8 observability/ops readiness gates")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--out", default="observability/evidence/phase8/gate_summary.json")
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    errors: list[str] = []
    checks: list[dict[str, Any]] = []

    missing = [path for path in REQUIRED_FILES if not (repo_root / path).exists()]
    file_check = {"name": "required_files", "pass": len(missing) == 0, "missing": missing}
    checks.append(file_check)
    if missing:
        errors.extend(f"missing_required_file:{item}" for item in missing)

    ok, telemetry = _run_json([sys.executable, "scripts/ci/check_telemetry_contract.py", "--repo-root", "."], repo_root)
    checks.append({"name": "telemetry_contract", **telemetry})
    if not ok or not telemetry.get("pass", False):
        errors.append("telemetry_contract_failed")

    dash_ok, dash_payload = _validate_dashboards(repo_root)
    checks.append({"name": "dashboards", "pass": dash_ok, **dash_payload})
    if not dash_ok:
        errors.extend(dash_payload.get("errors", []))

    alerts_ok, alerts_payload = _validate_alerts(repo_root)
    checks.append({"name": "alerts", "pass": alerts_ok, **alerts_payload})
    if not alerts_ok:
        errors.extend(alerts_payload.get("errors", []))

    slo_ok, slo_payload = _validate_slo(repo_root)
    checks.append({"name": "slo", "pass": slo_ok, **slo_payload})
    if not slo_ok:
        errors.extend(slo_payload.get("errors", []))

    soak_ok, soak_payload = _validate_soak(repo_root)
    checks.append({"name": "soak", "pass": soak_ok, **soak_payload})
    if not soak_ok:
        errors.extend(soak_payload.get("errors", []))

    evidence_dir = repo_root / "observability/evidence/phase8"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / "dashboard_checksums.json").write_text(
        json.dumps(dash_payload.get("checksums", {}), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (evidence_dir / "alert_lint.json").write_text(
        json.dumps(alerts_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    final = {"pass": len(errors) == 0, "errors": errors, "checks": checks}
    out_path = (repo_root / args.out).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(final, ensure_ascii=False, indent=2))
    return 0 if final["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
