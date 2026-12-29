from __future__ import annotations

from aria.core.brain.semantic_outcome import evaluate_semantic_outcome
from aria.core.brain.state import create_initial_state
from aria.core.schemas.execution import ExecutionResult


def _semantic_state(
    *,
    capability: str,
    expected_output_keys: list[str] | None = None,
) -> dict:
    state = create_initial_state(
        session_id="sess-semantic",
        user_id="user-semantic",
        goal="semantic test",
        domain="generic",
    )
    state["_semantic_eval_capability"] = capability
    state["_semantic_eval_expected_output_keys"] = list(expected_output_keys or [])
    return state


def _execution_result(payload: dict, *, success: bool = True) -> ExecutionResult:
    result = ExecutionResult(call_id="call-semantic", success=success, status="completed" if success else "failed", result=payload)
    result.mark_completed(success=success)
    return result


def test_execution_result_semantic_fields_default_backward_compatible() -> None:
    result = _execution_result({"ok": True})
    dumped = result.model_dump(mode="json")

    assert result.semantic_success is True
    assert result.semantic_score == 1.0
    assert result.semantic_reason is None
    assert result.structured_outcome_summary is None
    assert dumped["semantic_success"] is True
    assert dumped["semantic_score"] == 1.0
    assert "semantic_reason" in dumped
    assert "structured_outcome_summary" in dumped


def test_web_structured_empty_success_is_annotated_semantic_failure() -> None:
    state = _semantic_state(capability="brain.extract_and_persist_offers")
    result = _execution_result({"offers": [], "jsonl_path": "tmp/offers.jsonl"})

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is True
    assert annotated.semantic_success is False
    assert annotated.semantic_score == 0.0
    assert annotated.semantic_reason == "structured_output_empty"
    assert annotated.structured_outcome_summary is not None
    assert annotated.structured_outcome_summary["collection_lengths"]["offers"] == 0


def test_web_structured_nonempty_success_remains_semantic_success() -> None:
    state = _semantic_state(capability="web.extract")
    result = _execution_result({"offers": [{"seller_name": "A"}]})

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is True
    assert annotated.semantic_success is True
    assert annotated.semantic_score == 1.0
    assert annotated.semantic_reason is None


def test_document_empty_content_is_semantic_failure() -> None:
    state = _semantic_state(capability="document.word.generate")
    result = _execution_result({"content": "   ", "output_path": "C:/tmp/report.docx"})

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is True
    assert annotated.semantic_success is False
    assert annotated.semantic_reason == "generated_content_empty"


def test_cli_empty_stdout_when_structured_expected_is_semantic_failure() -> None:
    state = _semantic_state(capability="cli.run", expected_output_keys=["stdout", "records"])
    result = _execution_result({"stdout": "", "structured": {}})

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is True
    assert annotated.semantic_success is False
    assert annotated.semantic_reason == "cli_empty_output_with_structured_expectation"


def test_unchanged_file_write_is_semantic_failure() -> None:
    state = _semantic_state(capability="desktop.save_file")
    result = _execution_result(
        {
            "file_path": "C:/tmp/out.txt",
            "file_size_before": 1024,
            "file_size_after": 1024,
        },
    )

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is True
    assert annotated.semantic_success is False
    assert annotated.semantic_reason == "side_effect_not_observed"


def test_execution_failure_is_semantically_failed() -> None:
    state = _semantic_state(capability="web.navigate")
    result = _execution_result({"error_code": "network"}, success=False)

    annotated = evaluate_semantic_outcome(result, state)

    assert annotated.success is False
    assert annotated.semantic_success is False
    assert annotated.semantic_reason == "execution_failed"
