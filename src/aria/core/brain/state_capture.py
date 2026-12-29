"""Deterministic observable state snapshot capture (Phase 46, additive only)."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from aria.core.schemas.execution import (
    APIStateSnapshot,
    CLIStateSnapshot,
    DocStateSnapshot,
    StateSnapshot,
    UIStateSnapshot,
    WebStateSnapshot,
)

_TOKEN_RE = re.compile(r"[\w\-]+", re.UNICODE)


def capture_state(context: dict[str, Any] | None) -> StateSnapshot:
    """Capture a deterministic domain snapshot from runtime context."""
    ctx = dict(context or {})
    domain = _infer_domain(ctx)
    if domain == "web":
        return capture_web_state(ctx)
    if domain in {"ui", "desktop"}:
        return capture_ui_state(ctx)
    if domain == "document":
        return capture_doc_state(ctx)
    if domain == "cli":
        return capture_cli_state(ctx)
    if domain == "api":
        return capture_api_state(ctx)

    base = StateSnapshot(
        domain=domain,
        snapshot_type="generic",
        primary_signature=_hash_json(_generic_signature_payload(ctx)),
        visible_content_hash=_hash_strings(_extract_strings(ctx, max_items=80)),
        affordance_signature=_hash_json(sorted(_extract_affordances(ctx))),
        metadata={
            "result_keys": sorted(_payload_result(ctx).keys()),
            "observation_keys": sorted(_payload_observation(ctx).keys()),
            "stage": str(ctx.get("stage") or ""),
        },
    )
    base.state_fingerprint = _hash_json(base.model_dump(mode="json", exclude={"state_fingerprint"}))
    return base


def capture_web_state(page: dict[str, Any] | None) -> WebStateSnapshot:
    """Capture deterministic web/browser state from runtime payloads."""
    ctx = dict(page or {})
    result = _payload_result(ctx)
    obs = _payload_observation(ctx)
    last_result = _payload_last_result(ctx)

    url = _first_str(
        result.get("current_url"),
        result.get("page_url"),
        result.get("url"),
        obs.get("current_url"),
        last_result.get("current_url"),
        last_result.get("page_url"),
        last_result.get("url"),
    )
    title = _first_str(result.get("title"), obs.get("window_title"), last_result.get("title"))
    visible_ui_refs = _str_list(obs.get("visible_ui_refs")) or _str_list(last_result.get("visible_ui_refs"))
    blockers = _str_list(obs.get("blockers")) or _str_list(last_result.get("blockers"))

    dom_payload = {
        "result_keys": sorted(result.keys()),
        "observation_keys": sorted(obs.keys()),
        "visible_ui_refs": sorted(visible_ui_refs),
        "blockers": sorted(blockers),
        "page_signature": _first_str(obs.get("page_signature"), result.get("page_signature"), last_result.get("page_signature")),
        "dom_snapshot_ref": _first_str(obs.get("dom_snapshot_ref"), result.get("dom_snapshot_ref")),
        "collection_shapes": _collection_shapes(result),
    }
    network_payload = {
        "status": _first_scalar(result.get("status"), result.get("http_status"), result.get("status_code")),
        "response_headers_keys": sorted(_dict_keys(result.get("response_headers"))),
        "xhr_keys": sorted(_dict_keys(result.get("xhr"))),
        "api_keys": sorted(_dict_keys(result.get("api_response"))),
    }
    affordances = sorted(set(_extract_affordances(ctx)) | {"web"})
    visible_content_hash = _hash_strings(_extract_strings({"result": result, "obs": obs}, max_items=120))

    snapshot = WebStateSnapshot(
        domain="web",
        url=url,
        title=title,
        frame_signature=_hash_json(
            {
                "url": url,
                "title": title,
                "process_name": _first_str(obs.get("process_name"), result.get("process_name")),
            }
        ),
        dom_tree_signature=_hash_json(dom_payload),
        dom_topology_hash=_hash_json(
            {
                "result_keys": dom_payload["result_keys"],
                "observation_keys": dom_payload["observation_keys"],
                "visible_ui_ref_count": len(visible_ui_refs),
                "collection_shape_keys": [c.get("path") for c in dom_payload["collection_shapes"]],
            }
        ),
        network_signature=_hash_json(network_payload),
        network_response_signature=_hash_json(
            {
                "status": network_payload["status"],
                "response_headers_keys": network_payload["response_headers_keys"],
            }
        ),
        primary_signature=_hash_json({"url": url, "title": title, "dom": dom_payload, "network": network_payload}),
        visible_content_hash=visible_content_hash,
        affordance_signature=_hash_json(affordances),
        metadata={
            "stage": str(ctx.get("stage") or ""),
            "visible_ui_ref_count": len(visible_ui_refs),
            "blocker_count": len(blockers),
            "collection_candidate_count": len(dom_payload["collection_shapes"]),
            "result_keys": dom_payload["result_keys"],
            "observation_keys": dom_payload["observation_keys"],
        },
    )
    snapshot.state_fingerprint = _hash_json(snapshot.model_dump(mode="json", exclude={"state_fingerprint"}))
    return snapshot


def capture_ui_state(application: dict[str, Any] | None) -> UIStateSnapshot:
    """Capture deterministic desktop UI state from runtime payloads."""
    ctx = dict(application or {})
    result = _payload_result(ctx)
    obs = _payload_observation(ctx)
    controls = _controls_from_payload(result)
    labels = sorted([str(c.get("label") or "") for c in controls if str(c.get("label") or "")])
    control_types = sorted([str(c.get("control_type") or c.get("type") or "") for c in controls if str(c.get("control_type") or c.get("type") or "")])
    hierarchy_payload = {
        "control_count": len(controls),
        "control_types": control_types,
        "labels": labels[:80],
        "visible_ui_refs": sorted(_str_list(obs.get("visible_ui_refs"))),
    }
    snapshot = UIStateSnapshot(
        domain="ui",
        window_title=_first_str(obs.get("window_title"), result.get("window_title")),
        ui_tree_signature=_hash_json(hierarchy_payload),
        control_hierarchy_signature=_hash_json({"control_types": control_types, "count": len(controls)}),
        control_count=len(controls),
        label_hash=_hash_json(labels[:120]),
        primary_signature=_hash_json({"window_title": _first_str(obs.get("window_title"), result.get("window_title")), "hierarchy": hierarchy_payload}),
        visible_content_hash=_hash_strings(labels),
        affordance_signature=_hash_json(sorted(set(control_types + _extract_affordances(ctx)))),
        metadata={
            "stage": str(ctx.get("stage") or ""),
            "control_types": control_types[:32],
            "result_keys": sorted(result.keys()),
            "observation_keys": sorted(obs.keys()),
        },
    )
    snapshot.state_fingerprint = _hash_json(snapshot.model_dump(mode="json", exclude={"state_fingerprint"}))
    return snapshot


def capture_doc_state(document: dict[str, Any] | None) -> DocStateSnapshot:
    """Capture deterministic document state from runtime payloads."""
    ctx = dict(document or {})
    result = _payload_result(ctx)
    sections = _doc_sections(result)
    headings = [str(s.get("heading") or s.get("title") or "") for s in sections]
    body_blocks = [str(s.get("content") or s.get("text") or "") for s in sections]
    if not sections and isinstance(result.get("content"), str):
        body_blocks = [str(result.get("content") or "")]
    outline_payload = {"headings": headings, "section_count": len(sections)}
    snapshot = DocStateSnapshot(
        domain="document",
        outline_signature=_hash_json(outline_payload),
        section_signature=_hash_json(_section_shapes(sections)),
        body_structure_hash=_hash_strings(body_blocks),
        section_count=len(sections),
        primary_signature=_hash_json({"outline": outline_payload, "result_keys": sorted(result.keys())}),
        visible_content_hash=_hash_strings(headings + body_blocks),
        affordance_signature=_hash_json(sorted(set(_extract_affordances(ctx)))),
        metadata={
            "stage": str(ctx.get("stage") or ""),
            "result_keys": sorted(result.keys()),
        },
    )
    snapshot.state_fingerprint = _hash_json(snapshot.model_dump(mode="json", exclude={"state_fingerprint"}))
    return snapshot


def capture_cli_state(output_result: dict[str, Any] | None) -> CLIStateSnapshot:
    """Capture deterministic CLI state from runtime payloads."""
    ctx = dict(output_result or {})
    result = _payload_result(ctx)
    stdout = str(result.get("stdout") or "")
    stderr = str(result.get("stderr") or "")
    exit_code = _safe_int(_first_scalar(result.get("exit_code"), result.get("returncode"), result.get("code")))
    rows = result.get("rows")
    structured_payload = result.get("structured")
    token_pattern = _cli_token_pattern(stdout)
    snapshot = CLIStateSnapshot(
        domain="cli",
        stdout_hash=_hash_text(stdout),
        stderr_hash=_hash_text(stderr),
        token_pattern_signature=_hash_json(token_pattern),
        structured_parse_signature=_hash_json(_structured_signature(rows if rows is not None else structured_payload)),
        exit_code=exit_code,
        primary_signature=_hash_json({"exit_code": exit_code, "token_pattern": token_pattern, "result_keys": sorted(result.keys())}),
        visible_content_hash=_hash_text(stdout),
        affordance_signature=_hash_json(sorted(set(_extract_affordances(ctx)) | {"cli"})),
        metadata={
            "stage": str(ctx.get("stage") or ""),
            "stdout_line_count": len(stdout.splitlines()),
            "stderr_line_count": len(stderr.splitlines()),
            "result_keys": sorted(result.keys()),
        },
    )
    snapshot.state_fingerprint = _hash_json(snapshot.model_dump(mode="json", exclude={"state_fingerprint"}))
    return snapshot


def capture_api_state(response: dict[str, Any] | None) -> APIStateSnapshot:
    """Capture deterministic API/vendor response state from runtime payloads."""
    ctx = dict(response or {})
    result = _payload_result(ctx)
    payload = result.get("json")
    if payload is None:
        payload = result.get("data")
    status_code = _safe_int(_first_scalar(result.get("status_code"), result.get("status"), result.get("http_status")))
    schema_sig = _hash_json(_json_schema_shape(payload))
    entity_sig, entity_count = _payload_entity_signature(payload)
    snapshot = APIStateSnapshot(
        domain="api",
        status_code=status_code,
        json_schema_signature=schema_sig,
        payload_entity_signature=entity_sig,
        payload_hash=_hash_json(payload),
        entity_count=entity_count,
        primary_signature=_hash_json({"status_code": status_code, "schema": schema_sig, "entity": entity_sig}),
        visible_content_hash=_hash_strings(_extract_strings({"payload": payload}, max_items=120)),
        affordance_signature=_hash_json(sorted(set(_extract_affordances(ctx)) | {"api"})),
        metadata={
            "stage": str(ctx.get("stage") or ""),
            "result_keys": sorted(result.keys()),
        },
    )
    snapshot.state_fingerprint = _hash_json(snapshot.model_dump(mode="json", exclude={"state_fingerprint"}))
    return snapshot


def _infer_domain(ctx: dict[str, Any]) -> str:
    explicit = str(ctx.get("domain") or "").strip().lower()
    if explicit in {"web", "ui", "desktop", "document", "cli", "api"}:
        return "ui" if explicit == "desktop" else explicit
    capability = str(ctx.get("capability") or "").strip().lower()
    if capability.startswith("web.") or "browser" in capability:
        return "web"
    if capability.startswith("desktop.") or capability.startswith("windows."):
        return "ui"
    if capability.startswith("document.") or capability.startswith("doc."):
        return "document"
    if capability.startswith("cli.") or capability.startswith("shell."):
        return "cli"
    if capability.startswith("vendor.") or capability.startswith("api."):
        return "api"
    result = _payload_result(ctx)
    if "stdout" in result or "stderr" in result:
        return "cli"
    if "controls" in result:
        return "ui"
    if "sections" in result:
        return "document"
    if "json" in result:
        return "api"
    if any(k in result for k in ("current_url", "page_url", "url")):
        return "web"
    return explicit or "unknown"


def _payload_result(ctx: dict[str, Any]) -> dict[str, Any]:
    result = ctx.get("result")
    if hasattr(result, "model_dump"):
        try:
            dumped = result.model_dump(mode="json")
            return dumped if isinstance(dumped, dict) else {}
        except Exception:
            return {}
    return dict(result) if isinstance(result, dict) else {}


def _payload_observation(ctx: dict[str, Any]) -> dict[str, Any]:
    obs = ctx.get("observation")
    if hasattr(obs, "model_dump"):
        try:
            dumped = obs.model_dump(mode="json")
            return dumped if isinstance(dumped, dict) else {}
        except Exception:
            return {}
    return dict(obs) if isinstance(obs, dict) else {}


def _payload_last_result(ctx: dict[str, Any]) -> dict[str, Any]:
    last = ctx.get("last_result")
    return dict(last) if isinstance(last, dict) else {}


def _first_str(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _first_scalar(*values: Any) -> Any:
    for value in values:
        if isinstance(value, (str, int, float, bool)) or value is None:
            if value is not None or any(v is not None for v in values):
                return value
    return None


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if isinstance(item, str) and item.strip():
            out.append(item.strip())
    return out


def _dict_keys(value: Any) -> list[str]:
    if isinstance(value, dict):
        return [str(k) for k in value.keys()]
    return []


def _collection_shapes(result: dict[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for key in sorted(result.keys()):
        value = result.get(key)
        if isinstance(value, list):
            item_type = type(value[0]).__name__.lower() if value else "empty"
            sample_keys = sorted({str(k) for row in value[:5] if isinstance(row, dict) for k in row.keys()})
            out.append({"path": str(key), "length": len(value), "item_type": item_type, "sample_keys": sample_keys[:24]})
    return out[:40]


def _controls_from_payload(result: dict[str, Any]) -> list[dict[str, Any]]:
    controls = result.get("controls")
    if isinstance(controls, list):
        return [dict(c) for c in controls if isinstance(c, dict)][:200]
    tree = result.get("ui_tree")
    if isinstance(tree, list):
        return [dict(c) for c in tree if isinstance(c, dict)][:200]
    return []


def _doc_sections(result: dict[str, Any]) -> list[dict[str, Any]]:
    sections = result.get("sections")
    if isinstance(sections, list):
        return [dict(s) for s in sections if isinstance(s, dict)][:200]
    headings = result.get("headings")
    if isinstance(headings, list):
        return [{"heading": str(h)} for h in headings[:200]]
    return []


def _section_shapes(sections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for section in sections[:100]:
        out.append(
            {
                "keys": sorted([str(k) for k in section.keys()]),
                "heading_present": bool(str(section.get("heading") or section.get("title") or "").strip()),
                "content_len": len(str(section.get("content") or section.get("text") or "")),
            }
        )
    return out


def _cli_token_pattern(stdout: str) -> dict[str, Any]:
    lines = stdout.splitlines()
    tokens_per_line = [len(_TOKEN_RE.findall(line)) for line in lines[:40]]
    separators = {
        "comma": stdout.count(","),
        "pipe": stdout.count("|"),
        "tab": stdout.count("\t"),
        "colon": stdout.count(":"),
    }
    return {"line_count": len(lines), "tokens_per_line": tokens_per_line, "separators": separators}


def _structured_signature(value: Any) -> dict[str, Any]:
    if isinstance(value, list):
        return {
            "kind": "list",
            "len": len(value),
            "item_type": type(value[0]).__name__.lower() if value else "empty",
            "sample_keys": sorted({str(k) for row in value[:5] if isinstance(row, dict) for k in row.keys()})[:24],
        }
    if isinstance(value, dict):
        return {"kind": "dict", "keys": sorted([str(k) for k in value.keys()])[:80]}
    if value is None:
        return {"kind": "none"}
    return {"kind": type(value).__name__.lower()}


def _json_schema_shape(payload: Any) -> Any:
    if isinstance(payload, dict):
        return {str(k): _json_schema_shape(v) for k, v in sorted(payload.items(), key=lambda i: str(i[0]))}
    if isinstance(payload, list):
        if not payload:
            return ["empty"]
        sample = payload[:3]
        return [_json_schema_shape(sample[0])]
    return type(payload).__name__.lower()


def _payload_entity_signature(payload: Any) -> tuple[str, int]:
    if isinstance(payload, list):
        entity_count = len(payload)
        keys = sorted({str(k) for row in payload[:20] if isinstance(row, dict) for k in row.keys()})
        return _hash_json({"kind": "list", "len": entity_count, "keys": keys}), entity_count
    if isinstance(payload, dict):
        return _hash_json({"kind": "dict", "keys": sorted([str(k) for k in payload.keys()])}), len(payload)
    return _hash_json({"kind": type(payload).__name__.lower()}), 0


def _extract_affordances(ctx: dict[str, Any]) -> list[str]:
    capability = str(ctx.get("capability") or "").lower()
    hints: set[str] = set()
    for token in ("click", "navigate", "scroll", "type", "extract", "save", "run"):
        if token in capability:
            hints.add(token)
    result = _payload_result(ctx)
    obs = _payload_observation(ctx)
    if _str_list(obs.get("visible_ui_refs")):
        hints.add("visible_ui_refs")
    if any(k in result for k in ("offers", "rows", "items", "sections", "controls", "json")):
        hints.add("structured_output")
    return sorted(hints)


def _extract_strings(payload: Any, *, max_items: int) -> list[str]:
    out: list[str] = []

    def walk(node: Any, depth: int = 0) -> None:
        if len(out) >= max_items or depth > 4:
            return
        if isinstance(node, str):
            text = node.strip()
            if text:
                out.append(text[:240])
            return
        if isinstance(node, dict):
            for key in sorted(node.keys(), key=lambda x: str(x)):
                walk(node[key], depth + 1)
                if len(out) >= max_items:
                    return
            return
        if isinstance(node, list):
            for item in node[:20]:
                walk(item, depth + 1)
                if len(out) >= max_items:
                    return

    walk(payload)
    return out


def _generic_signature_payload(ctx: dict[str, Any]) -> dict[str, Any]:
    result = _payload_result(ctx)
    obs = _payload_observation(ctx)
    return {
        "capability": str(ctx.get("capability") or ""),
        "domain": str(ctx.get("domain") or ""),
        "result_keys": sorted(result.keys()),
        "observation_keys": sorted(obs.keys()),
    }


def _hash_json(value: Any) -> str:
    try:
        blob = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    except Exception:
        blob = str(value)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _hash_text(text: str | None) -> str:
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()


def _hash_strings(values: list[str]) -> str:
    return _hash_json(sorted([str(v) for v in values]))


def _safe_int(value: Any) -> int | None:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None

