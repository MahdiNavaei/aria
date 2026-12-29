from __future__ import annotations

from aria.core.brain.structural_intelligence import detect_drift, extract_structure, infer_schema, observe


def _pipeline(raw_context: dict) -> tuple[dict, dict, dict]:
    raw = observe(raw_context)
    structure = extract_structure(raw)
    schema = infer_schema(structure)
    return raw.model_dump(mode="json"), structure.model_dump(mode="json"), schema.model_dump(mode="json")


def test_structural_pipeline_is_deterministic_for_identical_raw_context() -> None:
    ctx = {
        "capability": "web.extract",
        "domain": "job_apply",
        "success": True,
        "result": {
            "offers": [
                {"seller": "A", "price": 10, "url": "https://example.com/a"},
                {"seller": "B", "price": 12, "url": "https://example.com/b"},
            ],
            "current_url": "https://example.com/offers",
        },
        "observation": {"current_url": "https://example.com/offers", "visible_ui_refs": ["offer_list", "cta"]},
    }
    a = _pipeline(ctx)
    b = _pipeline(ctx)
    assert a == b


def test_web_golden_trace_detects_repetition_list_structure() -> None:
    _, structure, schema = _pipeline(
        {
            "capability": "web.extract",
            "success": True,
            "result": {
                "offers": [
                    {"seller": "S1", "price": 100, "sku": "dkp-1"},
                    {"seller": "S2", "price": 101, "sku": "dkp-2"},
                ],
            },
            "observation": {"current_url": "https://digikala.com/product/x", "visible_ui_refs": ["offers"]},
        }
    )
    collections = {c["path"]: c for c in structure["collection_candidates"]}
    assert "offers" in collections
    assert collections["offers"]["length"] == 2
    assert structure["affinity_scores"]["list"] > 0
    assert schema["primary_key_candidates"] and "sku" in schema["primary_key_candidates"]


def test_desktop_golden_trace_detects_form_control_group() -> None:
    _, structure, schema = _pipeline(
        {
            "capability": "desktop.inspect_ui",
            "success": True,
            "result": {
                "controls": [
                    {"label": "Name", "value": "", "control_type": "textbox"},
                    {"label": "Email", "value": "", "control_type": "textbox"},
                    {"label": "Submit", "value": "Submit", "control_type": "button"},
                ]
            },
            "observation": {"window_title": "Signup", "visible_ui_refs": ["name_input", "email_input", "submit"]},
        }
    )
    assert structure["affinity_scores"]["form"] >= 0.25
    entity_types = [e["entity_type"] for e in schema["inferred_entity_types"]]
    assert "field" in entity_types or "item" in entity_types


def test_cli_golden_trace_detects_table_like_output() -> None:
    _, structure, schema = _pipeline(
        {
            "capability": "cli.run",
            "success": True,
            "result": {
                "stdout": "NAME,STATUS\\nsvc-a,ok\\nsvc-b,ok",
                "rows": [
                    {"name": "svc-a", "status": "ok"},
                    {"name": "svc-b", "status": "ok"},
                ],
                "columns": ["name", "status"],
            },
        }
    )
    assert structure["affinity_scores"]["cli_table"] > 0
    assert "cli_table" in schema["domain_hints"] or structure["summary"]["top_affinity"] == "cli_table"


def test_document_golden_trace_detects_heading_sections() -> None:
    _, structure, schema = _pipeline(
        {
            "capability": "document.parse",
            "success": True,
            "result": {
                "sections": [
                    {"heading": "Intro", "content": "alpha"},
                    {"heading": "Results", "content": "beta"},
                ]
            },
        }
    )
    assert structure["affinity_scores"]["document_section"] > 0
    entity_types = [e["entity_type"] for e in schema["inferred_entity_types"]]
    assert "section" in entity_types


def test_api_schema_inference_detects_array_object_and_primary_key_candidates() -> None:
    _, structure, schema = _pipeline(
        {
            "capability": "vendor.api.call",
            "success": True,
            "result": {
                "json": [
                    {"id": 1, "name": "Alice", "code": "A1"},
                    {"id": 2, "name": "Bob", "code": "B1"},
                ]
            },
        }
    )
    assert structure["affinity_scores"]["json_api"] >= 0.35
    assert "id" in schema["primary_key_candidates"]
    assert "code" in schema["primary_key_candidates"]


def test_drift_detection_reports_minor_layout_change_without_schema_shift() -> None:
    _, prev_structure, _ = _pipeline(
        {
            "capability": "web.extract",
            "success": True,
            "result": {"offers": [{"id": "1", "price": 10}, {"id": "2", "price": 11}]},
            "observation": {"current_url": "https://example.com/a"},
        }
    )
    _, new_structure, _ = _pipeline(
        {
            "capability": "web.extract",
            "success": True,
            "result": {"offers": [{"id": "1", "price": 10}, {"id": "2", "price": 11}]},
            "observation": {"current_url": "https://example.com/a", "window_title": "Offers"},
        }
    )
    drift = detect_drift(prev_structure, new_structure).model_dump(mode="json")
    assert drift["changed"] is True
    assert drift["entity_change_score"] == 0.0
    assert drift["topology_change_score"] > 0.0
    assert drift["drift_kind"] in {"minor_layout_change", "major_topology_change"}


def test_drift_detection_reports_schema_shift_for_major_entity_additions() -> None:
    _, prev_structure, _ = _pipeline(
        {
            "capability": "web.extract",
            "success": True,
            "result": {"offers": [{"sku": "x", "price": 10}]},
        }
    )
    _, new_structure, _ = _pipeline(
        {
            "capability": "web.extract",
            "success": True,
            "result": {
                "offers": [{"sku": "x", "price": 10}, {"sku": "y", "price": 12}],
                "reviews": [{"id": "r1", "score": 5}, {"id": "r2", "score": 4}],
            },
        }
    )
    drift = detect_drift(prev_structure, new_structure).model_dump(mode="json")
    assert drift["changed"] is True
    assert drift["schema_changed"] is True
    assert drift["entity_change_score"] > 0.0
    assert drift["drift_kind"] == "schema_shift"


def test_drift_detection_ignores_semantic_text_change_when_structure_is_same() -> None:
    _, prev_structure, _ = _pipeline(
        {
            "capability": "document.parse",
            "success": True,
            "result": {"sections": [{"heading": "Intro", "content": "alpha"}]},
        }
    )
    _, new_structure, _ = _pipeline(
        {
            "capability": "document.parse",
            "success": True,
            "result": {"sections": [{"heading": "Intro", "content": "changed semantic text only"}]},
        }
    )
    drift = detect_drift(prev_structure, new_structure).model_dump(mode="json")
    assert drift["changed"] is False
    assert drift["drift_kind"] == "none"
    assert drift["significance_score"] == 0.0

