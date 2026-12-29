from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml

from scripts.engine.models import RetryPolicy, ScenarioSpec


def _ensure_dict(value: Any, *, field_name: str, source: Path) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    raise ValueError(f"{source}: field '{field_name}' must be an object")


def _ensure_list(value: Any, *, field_name: str, source: Path) -> list[dict[str, Any]]:
    if isinstance(value, list):
        out: list[dict[str, Any]] = []
        for item in value:
            if not isinstance(item, dict):
                raise ValueError(f"{source}: field '{field_name}' entries must be objects")
            out.append(dict(item))
        return out
    raise ValueError(f"{source}: field '{field_name}' must be a list")


def load_spec(path: Path) -> ScenarioSpec:
    if path.suffix.lower() in {".yaml", ".yml"}:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    elif path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
    else:
        raise ValueError(f"Unsupported spec format: {path}")
    if not isinstance(payload, dict):
        raise ValueError(f"{path}: spec root must be object")

    scenario_id = str(payload.get("id") or "").strip()
    name = str(payload.get("name") or "").strip()
    description = str(payload.get("description") or "").strip()
    module = str(payload.get("module") or "").strip()
    if not scenario_id or not name or not module:
        raise ValueError(f"{path}: id/name/module are required")

    retry_cfg = _ensure_dict(payload.get("retry") or {}, field_name="retry", source=path)
    retry = RetryPolicy(
        max_retries=int(retry_cfg.get("max_retries", 2)),
        stop_on_repeated_failure=bool(retry_cfg.get("stop_on_repeated_failure", True)),
    )
    if retry.max_retries < 0:
        raise ValueError(f"{path}: retry.max_retries must be >= 0")

    spec = ScenarioSpec(
        scenario_id=scenario_id,
        name=name,
        description=description,
        module=module,
        preconditions=_ensure_dict(payload.get("preconditions") or {}, field_name="preconditions", source=path),
        steps=_ensure_list(payload.get("steps") or [], field_name="steps", source=path),
        validators=_ensure_dict(payload.get("validators") or {}, field_name="validators", source=path),
        timeouts=_ensure_dict(payload.get("timeouts") or {}, field_name="timeouts", source=path),
        retry=retry,
        evidence=_ensure_dict(payload.get("evidence") or {}, field_name="evidence", source=path),
        source_path=path.resolve(),
    )
    return spec


def load_specs(spec_dir: Path) -> list[ScenarioSpec]:
    if not spec_dir.exists():
        raise FileNotFoundError(f"spec directory not found: {spec_dir}")
    candidates = sorted(
        [
            *spec_dir.glob("*.yaml"),
            *spec_dir.glob("*.yml"),
            *spec_dir.glob("*.json"),
        ],
    )
    specs = [load_spec(path) for path in candidates]
    ids = [spec.scenario_id for spec in specs]
    duplicates = {item for item in ids if ids.count(item) > 1}
    if duplicates:
        dup_text = ", ".join(sorted(duplicates))
        raise ValueError(f"duplicate scenario ids: {dup_text}")
    return specs

