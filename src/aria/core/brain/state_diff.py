"""Deterministic observable state diff engine (Phase 46, additive only)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from aria.core.schemas.execution import (
    APIStateDiff,
    APIStateSnapshot,
    CLIStateDiff,
    CLIStateSnapshot,
    DocStateDiff,
    DocStateSnapshot,
    StateDiffReport,
    StateSnapshot,
    UIStateDiff,
    UIStateSnapshot,
    WebStateDiff,
    WebStateSnapshot,
)


def diff_states(
    prev_state: StateSnapshot | dict[str, Any] | None,
    curr_state: StateSnapshot | dict[str, Any] | None,
) -> StateDiffReport:
    """Diff snapshots deterministically and return a domain-specific diff report."""
    prev = _coerce_snapshot(prev_state)
    curr = _coerce_snapshot(curr_state)
    domain = _diff_domain(prev, curr)
    if domain == "web":
        return diff_web_state(_coerce_web(prev), _coerce_web(curr))
    if domain == "ui":
        return diff_ui_state(_coerce_ui(prev), _coerce_ui(curr))
    if domain == "document":
        return diff_doc_state(_coerce_doc(prev), _coerce_doc(curr))
    if domain == "cli":
        return diff_cli_state(_coerce_cli(prev), _coerce_cli(curr))
    if domain == "api":
        return diff_api_state(_coerce_api(prev), _coerce_api(curr))
    return _diff_generic_state(prev, curr)


def diff_web_state(prev: WebStateSnapshot, curr: WebStateSnapshot) -> WebStateDiff:
    """Diff web snapshots (DOM/network/content/affordances)."""
    dom_topology_changed = str(prev.dom_topology_hash or "") != str(curr.dom_topology_hash or "")
    network_changed = str(prev.network_signature or "") != str(curr.network_signature or "")
    visible_content_changed = str(prev.visible_content_hash or "") != str(curr.visible_content_hash or "")
    affordance_changed = str(prev.affordance_signature or "") != str(curr.affordance_signature or "")
    url_changed = str(prev.url or "") != str(curr.url or "")
    title_changed = str(prev.title or "") != str(curr.title or "")

    changes = {
        "url": {"before": prev.url, "after": curr.url, "changed": url_changed},
        "title": {"before": prev.title, "after": curr.title, "changed": title_changed},
        "dom_topology": {"changed": dom_topology_changed},
        "network": {"changed": network_changed},
        "visible_content": {"changed": visible_content_changed},
        "affordances": {"changed": affordance_changed},
    }
    significance = _bounded_score(
        (0.35 if dom_topology_changed else 0.0)
        + (0.25 if network_changed else 0.0)
        + (0.15 if visible_content_changed else 0.0)
        + (0.10 if affordance_changed else 0.0)
        + (0.20 if url_changed else 0.0)
        + (0.10 if title_changed else 0.0)
    )
    effect = any([dom_topology_changed, network_changed, visible_content_changed, affordance_changed, url_changed, title_changed])
    report = WebStateDiff(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint="web",
        significance_score=significance,
        summary=_summary(effect, "web", significance),
        dom_topology_changed=dom_topology_changed,
        network_changed=network_changed,
        visible_content_changed=visible_content_changed,
        affordance_changed=affordance_changed,
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def diff_ui_state(prev: UIStateSnapshot, curr: UIStateSnapshot) -> UIStateDiff:
    """Diff desktop UI snapshots."""
    controls_changed = (prev.control_hierarchy_signature or "") != (curr.control_hierarchy_signature or "") or (
        int(prev.control_count or 0) != int(curr.control_count or 0)
    )
    labels_changed = (prev.label_hash or "") != (curr.label_hash or "")
    hierarchy_changed = (prev.ui_tree_signature or "") != (curr.ui_tree_signature or "")
    affordance_changed = (prev.affordance_signature or "") != (curr.affordance_signature or "")
    window_title_changed = (prev.window_title or "") != (curr.window_title or "")

    changes = {
        "window_title": {"before": prev.window_title, "after": curr.window_title, "changed": window_title_changed},
        "control_count": {"before": prev.control_count, "after": curr.control_count, "changed": prev.control_count != curr.control_count},
        "controls": {"changed": controls_changed},
        "labels": {"changed": labels_changed},
        "hierarchy": {"changed": hierarchy_changed},
        "affordances": {"changed": affordance_changed},
    }
    significance = _bounded_score(
        (0.35 if hierarchy_changed else 0.0)
        + (0.25 if controls_changed else 0.0)
        + (0.15 if labels_changed else 0.0)
        + (0.10 if affordance_changed else 0.0)
        + (0.10 if window_title_changed else 0.0)
    )
    effect = any([controls_changed, labels_changed, hierarchy_changed, affordance_changed, window_title_changed])
    report = UIStateDiff(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint="ui",
        significance_score=significance,
        summary=_summary(effect, "ui", significance),
        controls_changed=controls_changed,
        labels_changed=labels_changed,
        hierarchy_changed=hierarchy_changed,
        affordance_changed=affordance_changed,
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def diff_doc_state(prev: DocStateSnapshot, curr: DocStateSnapshot) -> DocStateDiff:
    """Diff document snapshots."""
    outline_changed = (prev.outline_signature or "") != (curr.outline_signature or "")
    sections_changed = (prev.section_signature or "") != (curr.section_signature or "") or (prev.section_count != curr.section_count)
    body_structure_changed = (prev.body_structure_hash or "") != (curr.body_structure_hash or "")
    changes = {
        "section_count": {"before": prev.section_count, "after": curr.section_count, "changed": prev.section_count != curr.section_count},
        "outline": {"changed": outline_changed},
        "sections": {"changed": sections_changed},
        "body_structure": {"changed": body_structure_changed},
    }
    significance = _bounded_score(
        (0.35 if outline_changed else 0.0) + (0.35 if sections_changed else 0.0) + (0.15 if body_structure_changed else 0.0)
    )
    effect = any([outline_changed, sections_changed, body_structure_changed])
    report = DocStateDiff(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint="document",
        significance_score=significance,
        summary=_summary(effect, "document", significance),
        outline_changed=outline_changed,
        sections_changed=sections_changed,
        body_structure_changed=body_structure_changed,
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def diff_cli_state(prev: CLIStateSnapshot, curr: CLIStateSnapshot) -> CLIStateDiff:
    """Diff CLI snapshots."""
    stdout_changed = (prev.stdout_hash or "") != (curr.stdout_hash or "")
    stderr_changed = (prev.stderr_hash or "") != (curr.stderr_hash or "")
    exit_code_changed = prev.exit_code != curr.exit_code
    semantic_structure_changed = (prev.structured_parse_signature or "") != (curr.structured_parse_signature or "") or (
        prev.token_pattern_signature or ""
    ) != (curr.token_pattern_signature or "")
    changes = {
        "exit_code": {"before": prev.exit_code, "after": curr.exit_code, "changed": exit_code_changed},
        "stdout": {"changed": stdout_changed},
        "stderr": {"changed": stderr_changed},
        "semantic_structure": {"changed": semantic_structure_changed},
    }
    significance = _bounded_score(
        (0.20 if stdout_changed else 0.0)
        + (0.10 if stderr_changed else 0.0)
        + (0.40 if exit_code_changed else 0.0)
        + (0.30 if semantic_structure_changed else 0.0)
    )
    effect = any([stdout_changed, stderr_changed, exit_code_changed, semantic_structure_changed])
    report = CLIStateDiff(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint="cli",
        significance_score=significance,
        summary=_summary(effect, "cli", significance),
        stdout_changed=stdout_changed,
        stderr_changed=stderr_changed,
        exit_code_changed=exit_code_changed,
        semantic_structure_changed=semantic_structure_changed,
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def diff_api_state(prev: APIStateSnapshot, curr: APIStateSnapshot) -> APIStateDiff:
    """Diff API/vendor snapshots."""
    status_code_changed = prev.status_code != curr.status_code
    schema_changed = (prev.json_schema_signature or "") != (curr.json_schema_signature or "")
    entity_count_changed = int(prev.entity_count or 0) != int(curr.entity_count or 0)
    payload_changed = (prev.payload_hash or "") != (curr.payload_hash or "")
    changes = {
        "status_code": {"before": prev.status_code, "after": curr.status_code, "changed": status_code_changed},
        "schema": {"changed": schema_changed},
        "entity_count": {"before": prev.entity_count, "after": curr.entity_count, "changed": entity_count_changed},
        "payload": {"changed": payload_changed},
    }
    significance = _bounded_score(
        (0.30 if status_code_changed else 0.0)
        + (0.35 if schema_changed else 0.0)
        + (0.20 if entity_count_changed else 0.0)
        + (0.15 if payload_changed else 0.0)
    )
    effect = any([status_code_changed, schema_changed, entity_count_changed, payload_changed])
    report = APIStateDiff(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint="api",
        significance_score=significance,
        summary=_summary(effect, "api", significance),
        status_code_changed=status_code_changed,
        schema_changed=schema_changed,
        entity_count_changed=entity_count_changed,
        payload_changed=payload_changed,
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def _diff_generic_state(prev: StateSnapshot, curr: StateSnapshot) -> StateDiffReport:
    changes = {
        "primary_signature": {"before": prev.primary_signature, "after": curr.primary_signature, "changed": prev.primary_signature != curr.primary_signature},
        "visible_content_hash": {"changed": prev.visible_content_hash != curr.visible_content_hash},
        "affordance_signature": {"changed": prev.affordance_signature != curr.affordance_signature},
        "metadata": {"changed": _fingerprint(prev.metadata) != _fingerprint(curr.metadata)},
    }
    effect = any(bool(v.get("changed")) for v in changes.values())
    significance = _bounded_score(sum(0.25 for v in changes.values() if bool(v.get("changed"))))
    report = StateDiffReport(
        effect_occurred=effect,
        changes=_canonical_changes(changes),
        domain_hint=_diff_domain(prev, curr),
        significance_score=significance,
        summary=_summary(effect, "generic", significance),
    )
    report.diff_fingerprint = _fingerprint(report.model_dump(mode="json", exclude={"diff_fingerprint"}))
    return report


def _coerce_snapshot(value: StateSnapshot | dict[str, Any] | None) -> StateSnapshot:
    if isinstance(value, StateSnapshot):
        return value
    if isinstance(value, dict):
        # Keep generic parse first; domain-specific coercers will re-parse as needed.
        return StateSnapshot.model_validate(value)
    return StateSnapshot()


def _coerce_web(value: StateSnapshot | dict[str, Any] | None) -> WebStateSnapshot:
    if isinstance(value, WebStateSnapshot):
        return value
    if isinstance(value, dict):
        return WebStateSnapshot.model_validate(value)
    if isinstance(value, StateSnapshot):
        return WebStateSnapshot.model_validate(value.model_dump(mode="json"))
    return WebStateSnapshot(domain="web")


def _coerce_ui(value: StateSnapshot | dict[str, Any] | None) -> UIStateSnapshot:
    if isinstance(value, UIStateSnapshot):
        return value
    if isinstance(value, dict):
        return UIStateSnapshot.model_validate(value)
    if isinstance(value, StateSnapshot):
        return UIStateSnapshot.model_validate(value.model_dump(mode="json"))
    return UIStateSnapshot(domain="ui")


def _coerce_doc(value: StateSnapshot | dict[str, Any] | None) -> DocStateSnapshot:
    if isinstance(value, DocStateSnapshot):
        return value
    if isinstance(value, dict):
        return DocStateSnapshot.model_validate(value)
    if isinstance(value, StateSnapshot):
        return DocStateSnapshot.model_validate(value.model_dump(mode="json"))
    return DocStateSnapshot(domain="document")


def _coerce_cli(value: StateSnapshot | dict[str, Any] | None) -> CLIStateSnapshot:
    if isinstance(value, CLIStateSnapshot):
        return value
    if isinstance(value, dict):
        return CLIStateSnapshot.model_validate(value)
    if isinstance(value, StateSnapshot):
        return CLIStateSnapshot.model_validate(value.model_dump(mode="json"))
    return CLIStateSnapshot(domain="cli")


def _coerce_api(value: StateSnapshot | dict[str, Any] | None) -> APIStateSnapshot:
    if isinstance(value, APIStateSnapshot):
        return value
    if isinstance(value, dict):
        return APIStateSnapshot.model_validate(value)
    if isinstance(value, StateSnapshot):
        return APIStateSnapshot.model_validate(value.model_dump(mode="json"))
    return APIStateSnapshot(domain="api")


def _diff_domain(prev: StateSnapshot, curr: StateSnapshot) -> str:
    p = str(prev.domain or "").strip().lower()
    c = str(curr.domain or "").strip().lower()
    if c:
        return c
    if p:
        return p
    return "unknown"


def _canonical_changes(changes: dict[str, Any]) -> dict[str, Any]:
    return json.loads(json.dumps(changes, ensure_ascii=False, sort_keys=True, default=str))


def _bounded_score(value: float) -> float:
    value = float(value)
    if value < 0:
        return 0.0
    if value > 1:
        return 1.0
    return round(value, 4)


def _summary(effect: bool, domain: str, significance: float) -> str:
    if not effect:
        return f"{domain}:no_observable_effect"
    if significance >= 0.6:
        return f"{domain}:significant_observable_change"
    if significance >= 0.25:
        return f"{domain}:moderate_observable_change"
    return f"{domain}:minor_observable_change"


def _fingerprint(payload: Any) -> str:
    try:
        blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    except Exception:
        blob = str(payload)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()

