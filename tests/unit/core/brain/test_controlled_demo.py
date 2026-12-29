from __future__ import annotations

from types import SimpleNamespace

import pytest

import aria.core.brain.nodes.executor as executor_module
from aria.core.artifacts.evidence_bundle import write_evidence_bundle
from aria.core.brain.controlled_demo import (
    build_controlled_page_title_plan,
    enforce_controlled_page_title_completion,
    is_controlled_page_title_goal,
    is_controlled_page_title_step,
)
from aria.core.brain.nodes.executor import ExecutorNode
from aria.core.brain.nodes.planner import PlannerNode
from aria.core.brain.nodes.reasoner import ReasonerNode
from aria.core.brain.state import TaskStatus, create_initial_state

GOAL = (
    "Navigate to https://example.com and report the page title. "
    "Do not click anything. Do not submit anything. Do not log in. "
    "Do not apply to jobs. Do not interact with irreversible external systems."
)
PYTHON_GOAL = (
    "Navigate to https://www.python.org/ and report the page title. "
    "Do not click anything. Do not submit anything. Do not log in. "
    "Do not apply to jobs. Do not interact with irreversible external systems."
)
PYTHON_DOWNLOADS_GOAL = (
    "Navigate to https://www.python.org/downloads/ and extract the page title, current visible "
    "Python version or release text, and primary download text. Do not click anything. "
    "Do not submit anything. Do not log in. Do not interact with irreversible external systems."
)
PYTHON_DOWNLOADS_MULTI_FIELD_GOAL = (
    "Navigate to https://www.python.org/downloads/ and extract the page title, main downloads "
    "header, current visible Python version or release text, primary download text, and release "
    "date if visible. Do not click anything. Do not submit anything. Do not log in. "
    "Do not apply to jobs. Do not interact with irreversible external systems."
)
PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL = (
    "Navigate to https://www.python.org/downloads/ and extract the page title, main downloads "
    "header, current visible Python version or release text, primary download text, release date "
    "if visible, standalone installer text, alternate OS links text, testing release links text, "
    "and release notes label. Do not click anything. Do not submit anything. Do not log in. "
    "Do not apply to jobs. Do not interact with irreversible external systems."
)
UNEXPECTED_POLICY_MESSAGE = "controlled demo must not initialize semantic policy memory"


def test_controlled_page_title_goal_and_plan_are_narrow_and_read_only() -> None:
    assert is_controlled_page_title_goal(GOAL) is True
    assert is_controlled_page_title_goal("Report the page title for https://other.example") is False
    assert is_controlled_page_title_goal(f"{GOAL} Then click the first link.") is False

    plan = build_controlled_page_title_plan(goal=GOAL)
    assert [step.capability for step in plan.steps] == ["web.navigate", "web.extract"]
    assert plan.steps[0].parameters == {"url": "https://example.com"}
    assert plan.steps[1].parameters == {"mode": "title"}
    assert (
        is_controlled_page_title_step(
            goal=GOAL,
            capability="web.navigate",
            parameters={"url": "https://example.com/path"},
        )
        is False
    )


def test_python_org_contract_is_exact_read_only_and_isolated() -> None:
    assert is_controlled_page_title_goal(PYTHON_GOAL) is True
    assert (
        is_controlled_page_title_goal(
            PYTHON_GOAL.replace("www.python.org/", "www.python.org/about/")
        )
        is False
    )
    assert is_controlled_page_title_goal(f"{PYTHON_GOAL} Then click the first link.") is False

    plan = build_controlled_page_title_plan(goal=PYTHON_GOAL)
    assert [step.capability for step in plan.steps] == ["web.navigate", "web.extract"]
    assert plan.steps[0].parameters == {"url": "https://www.python.org"}
    assert plan.steps[1].parameters == {"mode": "title"}
    assert (
        is_controlled_page_title_step(
            goal=PYTHON_GOAL,
            capability="web.navigate",
            parameters={"url": "https://www.python.org/"},
        )
        is True
    )
    assert (
        is_controlled_page_title_step(
            goal=PYTHON_GOAL,
            capability="web.navigate",
            parameters={"url": "https://example.com"},
        )
        is False
    )
    assert (
        is_controlled_page_title_step(
            goal=GOAL,
            capability="web.navigate",
            parameters={"url": "https://www.python.org"},
        )
        is False
    )


def test_plan_builder_rejects_non_contract_goal() -> None:
    with pytest.raises(ValueError, match="does not match"):
        build_controlled_page_title_plan(
            goal="Navigate to https://www.python.org/about/ and report the page title."
        )


def test_python_downloads_structured_contract_is_exact_and_read_only() -> None:
    assert is_controlled_page_title_goal(PYTHON_DOWNLOADS_GOAL) is True
    for rejected in (
        PYTHON_DOWNLOADS_GOAL.replace("www.python.org", "example.com"),
        PYTHON_DOWNLOADS_GOAL.replace("/downloads/", "/downloads/source/"),
        PYTHON_DOWNLOADS_GOAL.replace("/downloads/", "/downloads/?source=demo"),
        f"{PYTHON_DOWNLOADS_GOAL} Then click the download button.",
        f"{PYTHON_DOWNLOADS_GOAL} Then submit the search form.",
        f"{PYTHON_DOWNLOADS_GOAL} Then log in.",
        f"{PYTHON_DOWNLOADS_GOAL} Then apply to a job.",
    ):
        assert is_controlled_page_title_goal(rejected) is False

    plan = build_controlled_page_title_plan(goal=PYTHON_DOWNLOADS_GOAL)
    assert [step.capability for step in plan.steps] == ["web.navigate", "web.extract"]
    assert plan.steps[0].parameters == {"url": "https://www.python.org/downloads/"}
    assert plan.steps[1].parameters == {"mode": "python_downloads_structured"}
    assert is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_GOAL,
        capability="web.navigate",
        parameters={"url": "https://www.python.org/downloads/"},
    )
    assert not is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_GOAL,
        capability="web.navigate",
        parameters={"url": "https://www.python.org/"},
    )
    assert not is_controlled_page_title_step(
        goal=PYTHON_GOAL,
        capability="web.extract",
        parameters={"mode": "python_downloads_structured"},
    )


def test_python_downloads_multi_field_contract_is_exact_and_read_only() -> None:
    assert is_controlled_page_title_goal(PYTHON_DOWNLOADS_MULTI_FIELD_GOAL) is True
    for rejected in (
        PYTHON_DOWNLOADS_MULTI_FIELD_GOAL.replace("www.python.org", "example.com"),
        PYTHON_DOWNLOADS_MULTI_FIELD_GOAL.replace("/downloads/", "/downloads/source/"),
        PYTHON_DOWNLOADS_MULTI_FIELD_GOAL.replace("/downloads/", "/downloads/?source=demo"),
        f"{PYTHON_DOWNLOADS_MULTI_FIELD_GOAL} Then click the download button.",
        f"{PYTHON_DOWNLOADS_MULTI_FIELD_GOAL} Then fill the search form.",
        f"{PYTHON_DOWNLOADS_MULTI_FIELD_GOAL} Then submit the search form.",
        f"{PYTHON_DOWNLOADS_MULTI_FIELD_GOAL} Then log in.",
        f"{PYTHON_DOWNLOADS_MULTI_FIELD_GOAL} Then apply to a job.",
    ):
        assert is_controlled_page_title_goal(rejected) is False

    plan = build_controlled_page_title_plan(goal=PYTHON_DOWNLOADS_MULTI_FIELD_GOAL)
    assert [step.capability for step in plan.steps] == ["web.navigate", "web.extract"]
    assert plan.steps[0].parameters == {"url": "https://www.python.org/downloads/"}
    assert plan.steps[1].parameters == {"mode": "python_downloads_multi_field"}
    assert is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_MULTI_FIELD_GOAL,
        capability="web.extract",
        parameters={"mode": "python_downloads_multi_field"},
    )
    assert not is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_GOAL,
        capability="web.extract",
        parameters={"mode": "python_downloads_multi_field"},
    )


def test_python_downloads_richer_private_contract_is_exact_and_read_only() -> None:
    assert is_controlled_page_title_goal(PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL) is True
    for rejected in (
        PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL.replace("www.python.org", "example.com"),
        PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL.replace("/downloads/", "/downloads/source/"),
        PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL.replace("/downloads/", "/downloads/?source=demo"),
        f"{PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL} Then click the download button.",
        f"{PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL} Then fill the search form.",
        f"{PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL} Then submit the search form.",
        f"{PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL} Then log in.",
        f"{PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL} Then apply to a job.",
    ):
        assert is_controlled_page_title_goal(rejected) is False

    plan = build_controlled_page_title_plan(goal=PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL)
    assert [step.capability for step in plan.steps] == ["web.navigate", "web.extract"]
    assert plan.steps[0].parameters == {"url": "https://www.python.org/downloads/"}
    assert plan.steps[1].parameters == {"mode": "python_downloads_richer_private"}
    assert is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL,
        capability="web.extract",
        parameters={"mode": "python_downloads_richer_private"},
    )
    assert not is_controlled_page_title_step(
        goal=PYTHON_DOWNLOADS_MULTI_FIELD_GOAL,
        capability="web.extract",
        parameters={"mode": "python_downloads_richer_private"},
    )


@pytest.mark.asyncio
async def test_planner_uses_controlled_template_without_semantic_memory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def _emit(*_args, **_kwargs):
        return None

    monkeypatch.setattr("aria.core.brain.nodes.planner.EventEmitter.emit", _emit)
    state = create_initial_state("controlled-plan", "user", GOAL, "generic")

    update = await PlannerNode()(state)

    assert update["task_status"] == TaskStatus.EXECUTING
    assert [step.capability for step in update["plan"].steps] == ["web.navigate", "web.extract"]
    assert (
        update["memory_context"]["controlled_demo"]["semantic_memory_read"] == "skipped_by_contract"
    )
    assert (
        update["memory_context"]["controlled_demo"]["semantic_policy_lookup"]
        == "skipped_by_contract"
    )


@pytest.mark.asyncio
async def test_executor_skips_semantic_policy_lookup_for_controlled_steps(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _unexpected_policy_evaluator():
        raise AssertionError(UNEXPECTED_POLICY_MESSAGE)

    monkeypatch.setattr(executor_module, "get_policy_evaluator", _unexpected_policy_evaluator)
    state = create_initial_state("controlled-executor", "user", GOAL, "generic")
    state["plan"] = build_controlled_page_title_plan(goal=GOAL)

    policy = await ExecutorNode()._evaluate_policies(
        state,
        "web.navigate",
        {"url": "https://example.com"},
        0,
    )

    assert policy is None


@pytest.mark.asyncio
async def test_reasoner_deterministically_executes_controlled_steps() -> None:
    state = create_initial_state("controlled-reasoner", "user", GOAL, "generic")
    state["task_status"] = TaskStatus.EXECUTING
    state["plan"] = build_controlled_page_title_plan(goal=GOAL)
    state["current_observation"] = {"state": "ready", "page_url": "about:blank", "text_content": ""}

    update = await ReasonerNode()(state)

    assert update["reasoning_trace"] == "Deterministic execute_next for controlled page-title demo."
    assert update["reasoner_no_progress_replan_count"] == 0


def test_controlled_completion_requires_and_surfaces_verified_evidence(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.brain.controlled_demo.get_settings",
        lambda: SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(tmp_path))),
    )
    ref = write_evidence_bundle(
        base_dir=tmp_path / "evidence" / "2026-06-04" / "controlled-complete" / "step_2",
        evidence_bundle_id="evb_controlled",
        run_id="controlled-complete",
        step_id="step_2",
        capability="web.extract",
        artifacts={"result_payload_compact.json": {"title": "Example Domain"}},
    )
    ref_payload = ref.model_dump(mode="json")
    ref_payload["created_at"] = "2026-06-04T12:00:00Z"
    state = create_initial_state("controlled-complete", "user", GOAL, "generic")
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "title": "Example Domain",
        "current_url": "https://example.com/",
        "evidence_bundle_ref": ref_payload,
    }

    completed = enforce_controlled_page_title_completion(state)

    assert completed["task_status"] == TaskStatus.COMPLETED
    assert completed["demo_result"]["title"] == "Example Domain"
    assert "Title: Example Domain" in completed["last_response"]
    assert "manifest.json" in completed["last_response"]


def test_controlled_completion_fails_closed_without_title_or_evidence() -> None:
    state = create_initial_state("controlled-invalid", "user", GOAL, "generic")
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {"current_url": "https://example.com/"}

    failed = enforce_controlled_page_title_completion(state)

    assert failed["task_status"] == TaskStatus.FAILED
    assert failed["error_code"] == "controlled_demo_result_invalid"
    assert "missing_title" in failed["error_details"]["failures"]
    assert "missing_evidence_manifest" in failed["error_details"]["failures"]


def test_python_org_completion_requires_matching_url_and_surfaces_verified_evidence(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.brain.controlled_demo.get_settings",
        lambda: SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(tmp_path))),
    )
    ref = write_evidence_bundle(
        base_dir=tmp_path / "evidence" / "2026-06-04" / "python-complete" / "step_2",
        evidence_bundle_id="evb_python",
        run_id="python-complete",
        step_id="step_2",
        capability="web.extract",
        artifacts={"result_payload_compact.json": {"title": "Welcome to Python.org"}},
    )
    ref_payload = ref.model_dump(mode="json")
    ref_payload["created_at"] = "2026-06-04T12:00:00Z"
    state = create_initial_state("python-complete", "user", PYTHON_GOAL, "generic")
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "title": "Welcome to Python.org",
        "current_url": "https://www.python.org/",
        "evidence_bundle_ref": ref_payload,
    }

    completed = enforce_controlled_page_title_completion(state)

    assert completed["task_status"] == TaskStatus.COMPLETED
    assert completed["demo_result"]["title"] == "Welcome to Python.org"
    assert completed["demo_result"]["url"] == "https://www.python.org/"
    assert "Title: Welcome to Python.org" in completed["last_response"]

    state["last_result"]["current_url"] = "https://example.com/"
    failed = enforce_controlled_page_title_completion(state)
    assert failed["task_status"] == TaskStatus.FAILED
    assert "unexpected_or_missing_url" in failed["error_details"]["failures"]


def test_python_downloads_completion_requires_structured_fields() -> None:
    state = create_initial_state("downloads-incomplete", "user", PYTHON_DOWNLOADS_GOAL, "generic")
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "current_url": "https://www.python.org/downloads/",
    }

    failed = enforce_controlled_page_title_completion(state)

    assert failed["task_status"] == TaskStatus.FAILED
    assert "missing_release_or_version_text" in failed["error_details"]["failures"]
    assert "missing_primary_download_text" in failed["error_details"]["failures"]
    assert "missing_evidence_manifest" in failed["error_details"]["failures"]


def test_python_downloads_completion_surfaces_verified_structured_result(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.brain.controlled_demo.get_settings",
        lambda: SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(tmp_path))),
    )
    ref = write_evidence_bundle(
        base_dir=tmp_path / "evidence" / "2026-06-04" / "downloads-complete" / "step_2",
        evidence_bundle_id="evb_downloads",
        run_id="downloads-complete",
        step_id="step_2",
        capability="web.extract",
        artifacts={
            "result_payload_compact.json": {
                "page_title": "Download Python | Python.org",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
            },
        },
    )
    ref_payload = ref.model_dump(mode="json")
    ref_payload["created_at"] = "2026-06-04T12:00:00Z"
    state = create_initial_state("downloads-complete", "user", PYTHON_DOWNLOADS_GOAL, "generic")
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "current_url": "https://www.python.org/downloads/",
        "evidence_bundle_ref": ref_payload,
    }

    completed = enforce_controlled_page_title_completion(state)

    assert completed["task_status"] == TaskStatus.COMPLETED
    assert completed["demo_result"] == {
        "page_title": "Download Python | Python.org",
        "url": "https://www.python.org/downloads/",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "status": "completed",
        "evidence": (
            tmp_path
            / "evidence"
            / "2026-06-04"
            / "downloads-complete"
            / "step_2"
            / "evb_downloads"
            / "manifest.json"
        ).as_posix(),
    }
    assert "Release/version: Python 3.14.5" in completed["last_response"]
    assert "Primary download: Download Python install manager" in completed["last_response"]


def test_python_downloads_multi_field_completion_requires_header() -> None:
    state = create_initial_state(
        "downloads-multi-incomplete",
        "user",
        PYTHON_DOWNLOADS_MULTI_FIELD_GOAL,
        "generic",
    )
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "current_url": "https://www.python.org/downloads/",
    }

    failed = enforce_controlled_page_title_completion(state)

    assert failed["task_status"] == TaskStatus.FAILED
    assert "missing_page_header" in failed["error_details"]["failures"]
    assert "missing_evidence_manifest" in failed["error_details"]["failures"]


def test_python_downloads_multi_field_completion_surfaces_verified_result(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.brain.controlled_demo.get_settings",
        lambda: SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(tmp_path))),
    )
    ref = write_evidence_bundle(
        base_dir=tmp_path / "evidence" / "2026-06-05" / "downloads-multi" / "step_2",
        evidence_bundle_id="evb_downloads_multi",
        run_id="downloads-multi",
        step_id="step_2",
        capability="web.extract",
        artifacts={
            "result_payload_compact.json": {
                "page_title": "Download Python | Python.org",
                "page_header": "Download the latest version for Windows",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
                "release_date": "May 10, 2026",
            },
        },
    )
    ref_payload = ref.model_dump(mode="json")
    ref_payload["created_at"] = "2026-06-05T12:00:00Z"
    state = create_initial_state(
        "downloads-multi",
        "user",
        PYTHON_DOWNLOADS_MULTI_FIELD_GOAL,
        "generic",
    )
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "current_url": "https://www.python.org/downloads/",
        "evidence_bundle_ref": ref_payload,
    }

    completed = enforce_controlled_page_title_completion(state)

    assert completed["task_status"] == TaskStatus.COMPLETED
    assert completed["demo_result"] == {
        "page_title": "Download Python | Python.org",
        "url": "https://www.python.org/downloads/",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "status": "completed",
        "evidence": (
            tmp_path
            / "evidence"
            / "2026-06-05"
            / "downloads-multi"
            / "step_2"
            / "evb_downloads_multi"
            / "manifest.json"
        ).as_posix(),
        "page_header": "Download the latest version for Windows",
        "release_date": "May 10, 2026",
    }
    assert "Page header: Download the latest version for Windows" in completed["last_response"]
    assert "Release date: May 10, 2026" in completed["last_response"]


def test_python_downloads_richer_private_completion_requires_all_richer_fields() -> None:
    state = create_initial_state(
        "downloads-richer-incomplete",
        "user",
        PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL,
        "generic",
    )
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "current_url": "https://www.python.org/downloads/",
    }

    failed = enforce_controlled_page_title_completion(state)

    assert failed["task_status"] == TaskStatus.FAILED
    failures = failed["error_details"]["failures"]
    assert "missing_release_date" in failures
    assert "missing_standalone_installer_text" in failures
    assert "missing_alternate_os_links_text" in failures
    assert "missing_testing_release_links_text" in failures
    assert "missing_release_notes_label" in failures
    assert "missing_evidence_manifest" in failures


def test_python_downloads_richer_private_completion_surfaces_verified_result(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "aria.core.brain.controlled_demo.get_settings",
        lambda: SimpleNamespace(learning=SimpleNamespace(artifacts_dir=str(tmp_path))),
    )
    ref = write_evidence_bundle(
        base_dir=tmp_path / "evidence" / "2026-06-05" / "downloads-richer" / "step_2",
        evidence_bundle_id="evb_downloads_richer",
        run_id="downloads-richer",
        step_id="step_2",
        capability="web.extract",
        artifacts={
            "result_payload_compact.json": {
                "page_title": "Download Python | Python.org",
                "page_header": "Download the latest version for Windows",
                "release_or_version_text": "Python 3.14.5",
                "primary_download_text": "Download Python install manager",
                "release_date": "May 10, 2026",
                "standalone_installer_text": (
                    "Or get the standalone installer for Python 3.14.5"
                ),
                "alternate_os_links_text": (
                    "Looking for Python with a different OS? Python for Windows, "
                    "Linux/UNIX, macOS, Android, other"
                ),
                "testing_release_links_text": (
                    "Want to help test development versions of Python 3.15? "
                    "Pre-releases, Docker images"
                ),
                "release_notes_label": "Release notes",
            },
        },
    )
    ref_payload = ref.model_dump(mode="json")
    ref_payload["created_at"] = "2026-06-05T12:00:00Z"
    state = create_initial_state(
        "downloads-richer",
        "user",
        PYTHON_DOWNLOADS_RICHER_PRIVATE_GOAL,
        "generic",
    )
    state["task_status"] = TaskStatus.COMPLETED
    state["last_result"] = {
        "page_title": "Download Python | Python.org",
        "page_header": "Download the latest version for Windows",
        "release_or_version_text": "Python 3.14.5",
        "primary_download_text": "Download Python install manager",
        "release_date": "May 10, 2026",
        "standalone_installer_text": "Or get the standalone installer for Python 3.14.5",
        "alternate_os_links_text": (
            "Looking for Python with a different OS? Python for Windows, Linux/UNIX, "
            "macOS, Android, other"
        ),
        "testing_release_links_text": (
            "Want to help test development versions of Python 3.15? Pre-releases, Docker images"
        ),
        "release_notes_label": "Release notes",
        "current_url": "https://www.python.org/downloads/",
        "evidence_bundle_ref": ref_payload,
    }

    completed = enforce_controlled_page_title_completion(state)

    assert completed["task_status"] == TaskStatus.COMPLETED
    assert completed["demo_result"]["standalone_installer_text"] == (
        "Or get the standalone installer for Python 3.14.5"
    )
    assert completed["demo_result"]["alternate_os_links_text"].startswith(
        "Looking for Python with a different OS?"
    )
    assert completed["demo_result"]["testing_release_links_text"].startswith(
        "Want to help test development versions"
    )
    assert completed["demo_result"]["release_notes_label"] == "Release notes"
    assert "Standalone installer: Or get the standalone installer" in completed["last_response"]
    assert "Alternate OS links: Looking for Python with a different OS?" in completed["last_response"]
    assert "Testing release links: Want to help test development versions" in completed["last_response"]
    assert "Release notes label: Release notes" in completed["last_response"]
