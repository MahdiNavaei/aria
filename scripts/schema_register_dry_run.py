#!/usr/bin/env python3
"""Schema Registry compatibility dry-run for ARIA Kafka contracts."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

import yaml


def _load_yaml(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _latest_schema_file(topic_dir: Path) -> Path | None:
    versions = [p for p in topic_dir.iterdir() if p.is_dir() and p.name.startswith("v")]
    if not versions:
        return None
    versions.sort(key=lambda p: int(p.name[1:]) if p.name[1:].isdigit() else -1)
    latest = versions[-1]
    schema_file = latest / "schema.json"
    return schema_file if schema_file.exists() else None


def _registry_request_once(registry_url: str, subject: str, schema_text: str, timeout_seconds: float) -> tuple[bool, str]:
    endpoint = f"{registry_url.rstrip('/')}/compatibility/subjects/{quote(subject, safe='')}/versions/latest"
    payload = json.dumps({"schemaType": "JSON", "schema": schema_text}).encode("utf-8")
    request = Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/vnd.schemaregistry.v1+json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout_seconds) as response:  # noqa: S310
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {}
        if exc.code == 404 and parsed.get("error_code") == 40401:
            return True, "subject_missing_bootstrap"
        return False, f"http_error:{exc.code}:{body}"
    except URLError as exc:
        return False, f"unavailable:{exc.reason}"
    except TimeoutError as exc:
        return False, f"unavailable:{exc}"
    except Exception as exc:  # noqa: BLE001
        return False, f"unavailable:{exc}"

    if bool(data.get("is_compatible")):
        return True, "compatible"
    return False, f"incompatible:{data}"


def _registry_request(
    registry_url: str,
    subject: str,
    schema_text: str,
    timeout_seconds: float,
    *,
    max_attempts: int = 3,
    retry_delay_seconds: float = 0.1,
) -> tuple[bool, str]:
    attempts = max(1, int(max_attempts))
    last_detail = "unavailable:unknown"
    for attempt in range(1, attempts + 1):
        ok, detail = _registry_request_once(registry_url, subject, schema_text, timeout_seconds)
        if ok or not detail.startswith("unavailable:") or attempt >= attempts:
            return ok, detail
        last_detail = detail
        time.sleep(retry_delay_seconds)
    return False, last_detail


def _resolve_registry_url(repo_root: Path, explicit_url: str | None) -> str:
    if explicit_url:
        return explicit_url
    env_url = os.getenv("KAFKA_SCHEMA_REGISTRY_URL", "").strip()
    if env_url:
        return env_url

    try:
        from aria.config import get_settings  # noqa: PLC0415
    except Exception:  # noqa: BLE001
        return "http://localhost:8081"

    return get_settings().kafka.schema_registry_url


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Schema Registry compatibility dry-run checks")
    parser.add_argument("--repo-root", default=".", help="Repository root path")
    parser.add_argument("--registry-url", default=None, help="Schema Registry URL override")
    parser.add_argument("--timeout-seconds", type=float, default=3.0)
    parser.add_argument(
        "--unavailable-exit-code",
        type=int,
        default=2,
        choices=[0, 2],
        help="Exit code when registry is unavailable",
    )
    args = parser.parse_args()

    repo_root = Path(args.repo_root).resolve()
    policy_path = repo_root / "contracts/kafka/compatibility_policy.yml"
    schemas_root = repo_root / "contracts/kafka/schemas"
    policy = _load_yaml(policy_path)
    rows = policy.get("topics", [])
    registry_url = _resolve_registry_url(repo_root, args.registry_url)

    results: list[dict[str, Any]] = []
    unavailable_seen = False
    failed = False
    for row in rows:
        if not isinstance(row, dict):
            continue
        topic = str(row.get("topic") or "")
        subject = str(row.get("subject") or "")
        schema_file = _latest_schema_file(schemas_root / topic)
        if not topic or not subject or schema_file is None:
            results.append(
                {
                    "topic": topic,
                    "subject": subject,
                    "status": "invalid_policy",
                    "detail": "missing topic/subject/schema",
                },
            )
            failed = True
            continue
        schema_text = schema_file.read_text(encoding="utf-8")
        ok, detail = _registry_request(registry_url, subject, schema_text, args.timeout_seconds)
        status = "pass" if ok else ("unavailable" if detail.startswith("unavailable:") else "fail")
        if status == "unavailable":
            unavailable_seen = True
        elif status == "fail":
            failed = True
        results.append(
            {
                "topic": topic,
                "subject": subject,
                "schema_file": str(schema_file.relative_to(repo_root).as_posix()),
                "status": status,
                "detail": detail,
            },
        )

    payload = {
        "registry_url": registry_url,
        "results": results,
        "unavailable_seen": unavailable_seen,
        "failed": failed,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))

    if failed:
        return 1
    if unavailable_seen:
        return args.unavailable_exit_code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
