"""Deterministic, additive structural intelligence layer (Phase 45)."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any
from urllib.parse import urlparse

from aria.core.schemas.execution import DriftReport, RawObservation, SchemaModel, StructureRepresentation

_TOKEN_RE = re.compile(r"[\w\-]+", re.UNICODE)
_KEY_CANDIDATES = ("id", "uuid", "key", "sku", "code", "url", "href", "slug", "name", "title")


def observe(raw_context: dict[str, Any] | None) -> RawObservation:
    """Map adapter/runtime raw context into a deterministic intermediate observation."""
    ctx = dict(raw_context or {})
    capability = str(ctx.get("capability") or "").strip()
    state_domain = str(ctx.get("domain") or "").strip()
    success = bool(ctx.get("success")) if "success" in ctx else None

    result_payload = _coerce_dict(ctx.get("result"))
    observation_payload = _coerce_dict(ctx.get("observation"))
    error_payload = _coerce_dict(ctx.get("error"))

    all_strings = _extract_strings(
        {
            "result": result_payload,
            "observation": observation_payload,
            "error": error_payload,
            "parameters": _coerce_dict(ctx.get("parameters")),
        },
        max_depth=4,
        max_items=120,
    )
    tokens = sorted({t for s in all_strings for t in _tokenize(s)})[:120]

    collections = _extract_collection_candidates(result_payload)
    linkage_points = sorted({*(_extract_linkage_points(result_payload)), *(_extract_linkage_points(observation_payload))})[:80]
    affordance_hints = _infer_affordance_hints(
        capability=capability,
        observation_payload=observation_payload,
        result_payload=result_payload,
    )

    domain = _infer_domain(capability=capability, state_domain=state_domain, result_payload=result_payload)
    scalar_signals: dict[str, Any] = {
        "success": success,
        "result_key_count": len(result_payload),
        "observation_key_count": len(observation_payload),
        "collection_candidate_count": len(collections),
        "linkage_point_count": len(linkage_points),
        "token_count": len(tokens),
    }
    for key in ("status", "exit_code", "error_code", "current_url", "page_url", "url"):
        value = result_payload.get(key) if key in result_payload else observation_payload.get(key)
        if isinstance(value, (str, int, float, bool)) or value is None:
            scalar_signals[key] = value

    raw = RawObservation(
        domain=domain,
        capability=capability or None,
        source_kind="execution_result",
        result_keys=sorted(result_payload.keys()),
        observation_keys=sorted(observation_payload.keys()),
        text_tokens=tokens,
        scalar_signals=scalar_signals,
        collection_candidates=collections,
        linkage_points=linkage_points,
        affordance_hints=affordance_hints,
    )
    raw.raw_fingerprint = _fingerprint(raw.model_dump(mode="json", exclude={"raw_fingerprint"}))
    return raw


def extract_structure(raw_observation: RawObservation | dict[str, Any] | None) -> StructureRepresentation:
    """Extract a stable structural representation from raw observation."""
    raw = _coerce_raw_observation(raw_observation)
    hierarchy_identifiers = sorted(
        {
            *[f"result:{k}" for k in raw.result_keys],
            *[f"observation:{k}" for k in raw.observation_keys],
            *[f"collection:{c.get('path')}" for c in raw.collection_candidates if c.get("path")],
        },
    )[:240]

    collection_candidates = [_normalize_collection_candidate(c) for c in raw.collection_candidates]
    collection_candidates.sort(key=lambda c: (str(c.get("path") or ""), str(c.get("item_kind") or "")))

    affinity_scores = _infer_affinity_scores(raw=raw, collections=collection_candidates)
    linkage_points = [
        _classify_linkage_point(link)
        for link in sorted(set(raw.linkage_points))
    ]
    interaction_affordances = _normalize_affordances(raw.affordance_hints, raw.domain)
    summary = {
        "hierarchy_identifier_count": len(hierarchy_identifiers),
        "token_count": len(raw.text_tokens or []),
        "collection_count": len(collection_candidates),
        "linkage_count": len(linkage_points),
        "affordance_count": len(interaction_affordances),
        "top_affinity": _top_affinity(affinity_scores),
    }

    rep = StructureRepresentation(
        domain=raw.domain,
        hierarchy_identifiers=hierarchy_identifiers,
        collection_candidates=collection_candidates,
        affinity_scores=affinity_scores,
        linkage_points=linkage_points,
        interaction_affordances=interaction_affordances,
        summary=summary,
    )
    rep.representation_fingerprint = _fingerprint(rep.model_dump(mode="json", exclude={"representation_fingerprint"}))
    return rep


def infer_schema(structure_representation: StructureRepresentation | dict[str, Any] | None) -> SchemaModel:
    """Infer a deterministic schema model from structural representation."""
    rep = _coerce_structure_representation(structure_representation)
    entity_types: list[dict[str, Any]] = []
    key_candidates: set[str] = set()
    boundaries: list[dict[str, Any]] = []

    for coll in rep.collection_candidates:
        path = str(coll.get("path") or "")
        sample_keys = [str(k) for k in coll.get("sample_keys") or [] if str(k)]
        normalized_sample_keys = sorted(set(sample_keys))
        entity_name = _infer_entity_name(path=path, sample_keys=normalized_sample_keys, domain=rep.domain)
        confidence = _safe_float(coll.get("homogeneous_ratio"), default=0.0)
        entity_types.append(
            {
                "entity_type": entity_name,
                "source_path": path,
                "sample_keys": normalized_sample_keys,
                "confidence": round(min(1.0, max(0.0, confidence or 0.0)), 4),
            }
        )
        for key in normalized_sample_keys:
            lowered = key.lower()
            if any(candidate == lowered or lowered.endswith(f"_{candidate}") for candidate in _KEY_CANDIDATES):
                key_candidates.add(key)
        boundaries.append(
            {
                "path": path,
                "length": int(coll.get("length") or 0),
                "item_kind": str(coll.get("item_kind") or "unknown"),
            }
        )

    for link in rep.linkage_points:
        raw = str(link.get("value") or "")
        if raw.startswith("http"):
            key_candidates.add("url")
        if raw and raw.count("/") >= 1:
            key_candidates.add("path")

    affinity_scores = {str(k): _safe_float(v) for k, v in (rep.affinity_scores or {}).items()}
    sorted_affinities = sorted(affinity_scores.items(), key=lambda item: (-item[1], item[0]))
    domain_hints = [name for name, score in sorted_affinities if score >= 0.2][:5]
    if not domain_hints and rep.domain:
        domain_hints = [rep.domain]

    interaction_hypotheses = _infer_interaction_hypotheses(rep)
    confidence_scores = {
        "entity_model_confidence": round(_average([e.get("confidence", 0.0) for e in entity_types]), 4),
        "schema_boundary_confidence": round(min(1.0, 0.2 + 0.2 * len(boundaries)), 4),
        "interaction_hypothesis_confidence": round(min(1.0, 0.2 + 0.15 * len(interaction_hypotheses)), 4),
    }

    model = SchemaModel(
        domain=rep.domain,
        inferred_entity_types=sorted(entity_types, key=lambda e: (str(e.get("source_path") or ""), str(e.get("entity_type") or ""))),
        primary_key_candidates=sorted(key_candidates),
        collection_boundaries=sorted(boundaries, key=lambda b: str(b.get("path") or "")),
        interaction_hypotheses=interaction_hypotheses,
        confidence_scores=confidence_scores,
        domain_hints=domain_hints,
    )
    model.schema_fingerprint = _fingerprint(model.model_dump(mode="json", exclude={"schema_fingerprint"}))
    return model


def detect_drift(
    prev_structure: StructureRepresentation | dict[str, Any] | None,
    new_structure: StructureRepresentation | dict[str, Any] | None,
) -> DriftReport:
    """Detect deterministic structural drift between two representations."""
    prev_rep = _coerce_structure_representation(prev_structure)
    new_rep = _coerce_structure_representation(new_structure)

    prev_ids = set(prev_rep.hierarchy_identifiers or [])
    new_ids = set(new_rep.hierarchy_identifiers or [])
    added_ids = sorted(new_ids - prev_ids)
    removed_ids = sorted(prev_ids - new_ids)
    topology_score = _normalized_diff_score(prev_ids, new_ids)

    prev_collections = _collection_signature_map(prev_rep)
    new_collections = _collection_signature_map(new_rep)
    changed_collections = sorted(
        {
            *[path for path in new_collections if path not in prev_collections],
            *[path for path in prev_collections if path not in new_collections],
            *[
                path
                for path in (set(prev_collections) & set(new_collections))
                if prev_collections[path] != new_collections[path]
            ],
        }
    )
    entity_score = _normalized_diff_score(
        {f"{k}:{v}" for k, v in prev_collections.items()},
        {f"{k}:{v}" for k, v in new_collections.items()},
    )

    prev_aff = _affordance_signature_set(prev_rep)
    new_aff = _affordance_signature_set(new_rep)
    changed_affordances = sorted(list((prev_aff - new_aff) | (new_aff - prev_aff)))
    affordance_score = _normalized_diff_score(prev_aff, new_aff)

    significance = round(min(1.0, (0.5 * topology_score) + (0.3 * entity_score) + (0.2 * affordance_score)), 4)
    topology_changed = topology_score > 0.0
    schema_changed = entity_score > 0.0
    affordance_changed = affordance_score > 0.0
    changed = any((topology_changed, schema_changed, affordance_changed))
    drift_kind = _drift_kind(topology_score, entity_score, affordance_score, changed)
    summary = (
        "no_structural_drift"
        if not changed
        else f"{drift_kind}: topology={topology_score:.3f}, entity={entity_score:.3f}, affordance={affordance_score:.3f}"
    )

    return DriftReport(
        changed=changed,
        drift_kind=drift_kind,
        topology_changed=topology_changed,
        schema_changed=schema_changed,
        affordance_changed=affordance_changed,
        topology_change_score=round(topology_score, 4),
        entity_change_score=round(entity_score, 4),
        affordance_change_score=round(affordance_score, 4),
        significance_score=significance,
        added_identifiers=added_ids[:80],
        removed_identifiers=removed_ids[:80],
        changed_collections=changed_collections[:80],
        changed_affordances=changed_affordances[:80],
        summary=summary,
    )


def _coerce_dict(value: Any) -> dict[str, Any]:
    if hasattr(value, "model_dump"):
        try:
            dumped = value.model_dump(mode="json")
            return dumped if isinstance(dumped, dict) else {}
        except Exception:
            return {}
    if isinstance(value, dict):
        return dict(value)
    return {}


def _coerce_raw_observation(value: RawObservation | dict[str, Any] | None) -> RawObservation:
    if isinstance(value, RawObservation):
        return value
    if isinstance(value, dict):
        return RawObservation.model_validate(value)
    return RawObservation()


def _coerce_structure_representation(value: StructureRepresentation | dict[str, Any] | None) -> StructureRepresentation:
    if isinstance(value, StructureRepresentation):
        return value
    if isinstance(value, dict):
        return StructureRepresentation.model_validate(value)
    return StructureRepresentation()


def _infer_domain(*, capability: str, state_domain: str, result_payload: dict[str, Any]) -> str:
    cap = capability.lower()
    if cap.startswith("web."):
        return "web"
    if cap.startswith("desktop."):
        return "desktop"
    if cap.startswith("cli.") or cap.startswith("shell."):
        return "cli"
    if cap.startswith("document.") or cap.startswith("doc."):
        return "document"
    if cap.startswith("vendor.") or cap.startswith("api."):
        return "api"
    if isinstance(result_payload.get("stdout"), str):
        return "cli"
    if isinstance(result_payload.get("json"), (dict, list)):
        return "api"
    if state_domain:
        return state_domain.lower()
    return "unknown"


def _extract_collection_candidates(payload: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for path, value in _walk_paths(payload, max_depth=5, max_items=200):
        if isinstance(value, list):
            item_kind = _list_item_kind(value)
            sample_keys = _sample_object_keys(value)
            homogeneous_ratio = _homogeneous_ratio(value)
            out.append(
                {
                    "path": path or "$",
                    "length": len(value),
                    "item_kind": item_kind,
                    "sample_keys": sample_keys,
                    "homogeneous_ratio": round(homogeneous_ratio, 4),
                }
            )
    out.sort(key=lambda row: (str(row.get("path") or ""), str(row.get("item_kind") or "")))
    return out[:80]


def _walk_paths(payload: Any, *, max_depth: int, max_items: int) -> list[tuple[str, Any]]:
    out: list[tuple[str, Any]] = []
    stack: list[tuple[str, Any, int]] = [("", payload, 0)]
    seen = 0
    while stack and seen < max_items:
        path, value, depth = stack.pop(0)
        out.append((path, value))
        seen += 1
        if depth >= max_depth:
            continue
        if isinstance(value, dict):
            for key in sorted(value.keys(), key=lambda x: str(x)):
                stack.append((f"{path}.{key}" if path else str(key), value[key], depth + 1))
        elif isinstance(value, list):
            for idx, item in enumerate(value[:6]):
                stack.append((f"{path}[{idx}]" if path else f"[{idx}]", item, depth + 1))
    return out


def _extract_strings(payload: Any, *, max_depth: int, max_items: int) -> list[str]:
    values: list[str] = []
    for _path, value in _walk_paths(payload, max_depth=max_depth, max_items=max_items):
        if isinstance(value, str):
            cleaned = value.strip()
            if cleaned:
                values.append(cleaned[:240])
    return values[: max_items]


def _extract_linkage_points(payload: Any) -> list[str]:
    out: list[str] = []
    for _path, value in _walk_paths(payload, max_depth=4, max_items=200):
        if isinstance(value, str):
            v = value.strip()
            if not v:
                continue
            if v.startswith(("http://", "https://", "file://")):
                out.append(v)
            elif "\\" in v or "/" in v:
                if len(v) <= 260 and any(ch.isalpha() for ch in v):
                    out.append(v)
    return out[:80]


def _infer_affordance_hints(*, capability: str, observation_payload: dict[str, Any], result_payload: dict[str, Any]) -> list[str]:
    hints: set[str] = set()
    cap = capability.lower()
    if "click" in cap:
        hints.add("click")
    if "scroll" in cap:
        hints.add("scroll")
    if "navigate" in cap:
        hints.add("navigate")
    if "type" in cap or "input" in cap:
        hints.add("type")
    if observation_payload.get("visible_ui_refs"):
        hints.add("visible_ui_refs")
    if observation_payload.get("blockers"):
        hints.add("blockers_present")
    for key in result_payload.keys():
        lowered = str(key).lower()
        if "url" in lowered:
            hints.add("linkage")
        if "rows" in lowered or "offers" in lowered or "items" in lowered:
            hints.add("collection_extraction")
        if "stdout" == lowered:
            hints.add("stdout")
        if "content" == lowered:
            hints.add("content")
    return sorted(hints)


def _infer_affinity_scores(*, raw: RawObservation, collections: list[dict[str, Any]]) -> dict[str, float]:
    scores = {
        "list": 0.0,
        "table": 0.0,
        "form": 0.0,
        "document_section": 0.0,
        "cli_table": 0.0,
        "json_api": 0.0,
    }
    domain = raw.domain.lower()
    if domain == "web":
        scores["list"] += 0.25
        scores["table"] += 0.10
    if domain == "desktop":
        scores["form"] += 0.25
    if domain == "document":
        scores["document_section"] += 0.30
    if domain == "cli":
        scores["cli_table"] += 0.25
    if domain == "api":
        scores["json_api"] += 0.35
    for coll in collections:
        length = int(coll.get("length") or 0)
        sample_keys = [str(k).lower() for k in coll.get("sample_keys") or []]
        path = str(coll.get("path") or "").lower()
        if length >= 2:
            scores["list"] += 0.15
        if length >= 2 and len(sample_keys) >= 2:
            scores["table"] += 0.2
        if any(k in {"label", "value", "field", "name"} for k in sample_keys):
            scores["form"] += 0.15
        if "section" in path or "heading" in path:
            scores["document_section"] += 0.2
        if "json" in path or raw.domain == "api":
            scores["json_api"] += 0.1
    if "stdout" in raw.affordance_hints:
        scores["cli_table"] += 0.15
    return {k: round(min(1.0, v), 4) for k, v in sorted(scores.items())}


def _classify_linkage_point(value: str) -> dict[str, Any]:
    parsed = urlparse(value) if value.startswith(("http://", "https://")) else None
    if parsed is not None and parsed.scheme:
        return {
            "kind": "url",
            "value": value,
            "host": parsed.netloc.lower(),
            "path": parsed.path or "/",
        }
    normalized = value.replace("\\", "/")
    return {
        "kind": "path",
        "value": value,
        "basename": normalized.rsplit("/", 1)[-1] if "/" in normalized else normalized,
    }


def _normalize_affordances(hints: list[str], domain: str) -> list[dict[str, Any]]:
    affordances: list[dict[str, Any]] = []
    for hint in sorted(set(hints or [])):
        kind = "generic"
        if hint in {"click", "navigate", "scroll", "type"}:
            kind = "interaction"
        elif hint == "visible_ui_refs":
            kind = "ui_surface"
        elif hint == "collection_extraction":
            kind = "extraction"
        elif hint == "stdout":
            kind = "cli_output"
        elif hint == "content":
            kind = "document_output"
        elif hint == "linkage":
            kind = "linkage"
        affordances.append({"kind": kind, "label": hint, "domain": domain})
    return affordances


def _normalize_collection_candidate(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "path": str(row.get("path") or "$"),
        "length": int(row.get("length") or 0),
        "item_kind": str(row.get("item_kind") or "unknown"),
        "sample_keys": sorted([str(k) for k in (row.get("sample_keys") or []) if str(k)]),
        "homogeneous_ratio": round(_safe_float(row.get("homogeneous_ratio"), default=0.0), 4),
    }


def _top_affinity(affinity_scores: dict[str, float]) -> str | None:
    if not affinity_scores:
        return None
    top_name, top_score = sorted(affinity_scores.items(), key=lambda item: (-float(item[1]), item[0]))[0]
    return top_name if float(top_score) > 0 else None


def _infer_entity_name(*, path: str, sample_keys: list[str], domain: str) -> str:
    lowered_path = path.lower()
    if "offer" in lowered_path:
        return "offer"
    if "row" in lowered_path:
        return "row"
    if "seller" in lowered_path:
        return "seller"
    if "field" in lowered_path or {"label", "value"} <= set(k.lower() for k in sample_keys):
        return "field"
    if "section" in lowered_path:
        return "section"
    if domain == "api" and sample_keys:
        return "api_record"
    if domain == "document":
        return "document_block"
    return "item"


def _infer_interaction_hypotheses(rep: StructureRepresentation) -> list[dict[str, Any]]:
    hypotheses: list[dict[str, Any]] = []
    affordances = rep.interaction_affordances or []
    labels = {str(a.get("label") or "") for a in affordances}
    if "scroll" in labels and any(int(c.get("length") or 0) == 0 for c in rep.collection_candidates):
        hypotheses.append(
            {
                "kind": "progressive_reveal",
                "hypothesis": "scroll_may_reveal_additional_collection_rows",
                "confidence": 0.55,
            }
        )
    if "click" in labels:
        hypotheses.append(
            {
                "kind": "interactive_expansion",
                "hypothesis": "clickable_surface_may_expand_hidden_structure",
                "confidence": 0.5,
            }
        )
    if rep.domain == "cli" and rep.affinity_scores.get("cli_table", 0.0) >= 0.3:
        hypotheses.append(
            {
                "kind": "delimiter_parse",
                "hypothesis": "stdout_contains_tabular_text",
                "confidence": 0.65,
            }
        )
    return sorted(hypotheses, key=lambda h: (str(h.get("kind") or ""), str(h.get("hypothesis") or "")))


def _collection_signature_map(rep: StructureRepresentation) -> dict[str, str]:
    out: dict[str, str] = {}
    for coll in rep.collection_candidates or []:
        path = str(coll.get("path") or "")
        keys = ",".join(sorted(str(k) for k in (coll.get("sample_keys") or [])))
        out[path] = f"{int(coll.get('length') or 0)}|{str(coll.get('item_kind') or '')}|{keys}"
    return out


def _affordance_signature_set(rep: StructureRepresentation) -> set[str]:
    out: set[str] = set()
    for aff in rep.interaction_affordances or []:
        out.add(f"{str(aff.get('kind') or '')}:{str(aff.get('label') or '')}")
    return out


def _normalized_diff_score(prev: set[str], new: set[str]) -> float:
    if not prev and not new:
        return 0.0
    union = prev | new
    if not union:
        return 0.0
    sym = (prev - new) | (new - prev)
    return len(sym) / max(1, len(union))


def _drift_kind(topology: float, entity: float, affordance: float, changed: bool) -> str:
    if not changed:
        return "none"
    if entity >= 0.45:
        return "schema_shift"
    if topology >= 0.45:
        return "major_topology_change"
    if affordance >= 0.35:
        return "affordance_change"
    return "minor_layout_change"


def _list_item_kind(items: list[Any]) -> str:
    if not items:
        return "empty"
    kinds = {type(item).__name__ for item in items[:6]}
    if len(kinds) == 1:
        return next(iter(kinds)).lower()
    return "mixed"


def _sample_object_keys(items: list[Any]) -> list[str]:
    keys: set[str] = set()
    for item in items[:6]:
        if isinstance(item, dict):
            for key in item.keys():
                keys.add(str(key))
    return sorted(keys)[:24]


def _homogeneous_ratio(items: list[Any]) -> float:
    if not items:
        return 0.0
    first_kind = type(items[0])
    same = 0
    for item in items:
        if type(item) is first_kind:
            same += 1
    return same / max(1, len(items))


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN_RE.findall(text or "") if t]


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _average(values: list[Any]) -> float:
    nums = [_safe_float(v) for v in values if v is not None]
    if not nums:
        return 0.0
    return sum(nums) / max(1, len(nums))


def _fingerprint(payload: dict[str, Any]) -> str:
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
