from __future__ import annotations

from aria.core.brain.state import ExecutionRecord, create_initial_state, deserialize_state, serialize_state
from aria.core.brain.state_capture import capture_state
from aria.core.brain.state_diff import diff_states
from aria.core.schemas.execution import StateDiffReport


def test_state_capture_and_diff_are_deterministic_for_identical_inputs() -> None:
    ctx = {
        "stage": "post_action",
        "capability": "web.extract",
        "domain": "web",
        "result": {"offers": [{"sku": "a", "price": 10}, {"sku": "b", "price": 12}], "current_url": "https://example.com"},
        "observation": {"current_url": "https://example.com", "visible_ui_refs": ["offers", "cta"]},
    }
    a_prev = capture_state(ctx)
    a_curr = capture_state(ctx)
    diff_a = diff_states(a_prev, a_curr)

    b_prev = capture_state(ctx)
    b_curr = capture_state(ctx)
    diff_b = diff_states(b_prev, b_curr)

    assert a_prev.model_dump(mode="json") == b_prev.model_dump(mode="json")
    assert a_curr.model_dump(mode="json") == b_curr.model_dump(mode="json")
    assert diff_a.model_dump(mode="json") == diff_b.model_dump(mode="json")


def test_web_dom_and_network_diff_detected() -> None:
    prev = capture_state(
        {
            "capability": "web.extract",
            "domain": "web",
            "result": {"offers": [{"sku": "a"}], "status": 200},
            "observation": {"current_url": "https://example.com/p1", "visible_ui_refs": ["offers"]},
        }
    )
    curr = capture_state(
        {
            "capability": "web.extract",
            "domain": "web",
            "result": {"offers": [{"sku": "a"}, {"sku": "b"}], "status": 200, "response_headers": {"etag": "x"}},
            "observation": {"current_url": "https://example.com/p1", "visible_ui_refs": ["offers", "seller_modal"]},
        }
    )
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["domain_hint"] == "web"
    assert diff["effect_occurred"] is True
    assert diff["dom_topology_changed"] is True


def test_desktop_ui_diff_detects_control_and_label_changes() -> None:
    prev = capture_state({"capability": "desktop.inspect_ui", "result": {"controls": [{"label": "Name", "control_type": "textbox"}]}})
    curr = capture_state(
        {
            "capability": "desktop.inspect_ui",
            "result": {
                "controls": [
                    {"label": "Name", "control_type": "textbox"},
                    {"label": "Submit", "control_type": "button"},
                ]
            },
        }
    )
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["domain_hint"] == "ui"
    assert diff["controls_changed"] is True
    assert diff["effect_occurred"] is True


def test_document_outline_diff_detects_new_sections() -> None:
    prev = capture_state({"capability": "document.parse", "result": {"sections": [{"heading": "Intro", "content": "a"}]}})
    curr = capture_state(
        {
            "capability": "document.parse",
            "result": {"sections": [{"heading": "Intro", "content": "a"}, {"heading": "Results", "content": "b"}]},
        }
    )
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["domain_hint"] == "document"
    assert diff["sections_changed"] is True
    assert diff["effect_occurred"] is True


def test_cli_semantic_tokenizer_diff_detects_table_pattern_change() -> None:
    prev = capture_state({"capability": "cli.run", "result": {"stdout": "a,b\\n1,2", "exit_code": 0}})
    curr = capture_state(
        {
            "capability": "cli.run",
            "result": {"stdout": "name,status\\nsvc-a,ok\\nsvc-b,ok", "rows": [{"name": "svc-a"}, {"name": "svc-b"}], "exit_code": 0},
        }
    )
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["domain_hint"] == "cli"
    assert diff["semantic_structure_changed"] is True
    assert diff["effect_occurred"] is True


def test_api_json_diff_detects_schema_and_entity_changes() -> None:
    prev = capture_state({"capability": "vendor.api.call", "result": {"status_code": 200, "json": [{"id": 1, "name": "A"}]}})
    curr = capture_state(
        {
            "capability": "vendor.api.call",
            "result": {"status_code": 200, "json": [{"id": 1, "name": "A", "code": "X"}, {"id": 2, "name": "B", "code": "Y"}]},
        }
    )
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["domain_hint"] == "api"
    assert diff["schema_changed"] is True
    assert diff["entity_count_changed"] is True
    assert diff["effect_occurred"] is True


def test_effect_detection_no_change_returns_false() -> None:
    snap = capture_state({"capability": "cli.run", "result": {"stdout": "ok", "exit_code": 0}})
    diff = diff_states(snap, snap).model_dump(mode="json")
    assert diff["effect_occurred"] is False
    assert diff["significance_score"] == 0.0


def test_effect_detection_trivial_content_change_is_categorized_minor() -> None:
    prev = capture_state({"capability": "document.parse", "result": {"content": "hello"}})
    curr = capture_state({"capability": "document.parse", "result": {"content": "hello world"}})
    diff = diff_states(prev, curr).model_dump(mode="json")
    assert diff["effect_occurred"] is True
    assert "minor" in str(diff["summary"]) or "moderate" in str(diff["summary"])


def test_execution_history_state_diff_report_serializes_and_deserializes() -> None:
    state = create_initial_state("sess-46", "user-46", "Goal", "generic")
    record = ExecutionRecord(
        step_id="s1",
        capability="cli.run",
        parameters={"cmd": "echo ok"},
        started_at=state["start_time"],
        success=True,
        result={"ok": True},
    )
    record.state_diff_report = StateDiffReport(
        effect_occurred=True,
        changes={"stdout": {"changed": True}},
        domain_hint="cli",
        diff_type="cli",
        significance_score=0.3,
        diff_fingerprint="abc",
        summary="cli:minor_observable_change",
    )
    state["execution_history"].append(record)
    serialized = serialize_state(state)
    restored = deserialize_state(serialized)
    restored_record = restored["execution_history"][-1]
    assert restored_record.state_diff_report is not None
    assert restored_record.state_diff_report.domain_hint == "cli"
    assert restored_record.state_diff_report.effect_occurred is True

