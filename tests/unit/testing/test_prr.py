from __future__ import annotations

import pytest

from aria.testing.prr.checklist import PRRCategory, PRRChecklist, PRRItem, PRRSeverity
from aria.testing.prr.report import PRRItemResult, PRRReport
from aria.testing.prr.runner import PRRRunner


def test_default_prr_checklist_has_blockers() -> None:
    checklist = PRRChecklist.get_default()
    blocker_ids = {item.id for item in checklist.items if item.severity == PRRSeverity.BLOCKER}
    assert "test_unit" in blocker_ids
    assert "sec_trust" in blocker_ids


def test_prr_report_blocker_blocks_release() -> None:
    report = PRRReport(checklist_version="test")
    report.results = [
        PRRItemResult(
            item_id="x",
            category=PRRCategory.SECURITY,
            severity=PRRSeverity.BLOCKER,
            title="critical gate",
            passed=False,
        ),
    ]
    report.calculate_summary()
    assert report.release_allowed is False
    assert report.blockers
    assert "BLOCKED" in report.release_recommendation


@pytest.mark.asyncio
async def test_prr_runner_with_mocked_checks_passes() -> None:
    checklist = PRRChecklist(
        version="unit-test",
        items=[
            PRRItem(
                id="unit",
                category=PRRCategory.TESTING,
                severity=PRRSeverity.BLOCKER,
                title="unit tests",
                description="unit tests pass",
                check_function="check_unit_tests",
            ),
            PRRItem(
                id="readme",
                category=PRRCategory.DOCUMENTATION,
                severity=PRRSeverity.MINOR,
                title="readme",
                description="reviewed",
                verification_method="manual",
            ),
        ],
    )
    runner = PRRRunner(checklist=checklist)

    async def fake_check() -> tuple[bool, str]:
        return True, "ok"

    runner._checks["check_unit_tests"] = fake_check
    report = await runner.run_prr(skip_manual=True)

    assert report.release_allowed is True
    assert report.passed_items == 1
    assert report.skipped_items == 1


@pytest.mark.asyncio
async def test_prr_runner_failing_blocker_prevents_release() -> None:
    checklist = PRRChecklist(
        version="unit-test",
        items=[
            PRRItem(
                id="unit",
                category=PRRCategory.TESTING,
                severity=PRRSeverity.BLOCKER,
                title="unit tests",
                description="unit tests pass",
                check_function="check_unit_tests",
            ),
        ],
    )
    runner = PRRRunner(checklist=checklist)

    async def fake_check() -> tuple[bool, str]:
        return False, "failed"

    runner._checks["check_unit_tests"] = fake_check
    report = await runner.run_prr()

    assert report.release_allowed is False
    assert report.failed_items == 1
