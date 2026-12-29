from aria.utils.qa_report import public_resume_scenario_report


def test_public_qa_report_keeps_outcomes_but_not_raw_identity_or_traces():
    source = {
        "generated_at": "2026-01-02T03:04:05+00:00",
        "resume_path": "/private/candidate.pdf",
        "user_id": "private-user",
        "parse": {
            "display_name": "Test Candidate",
            "email": "candidate@example.com",
            "phone": "+1 555 123 4567",
            "linkedin_url": "https://example.com/personal-profile",
            "skills_count": 14,
            "checks": {"quality_ok": True, "has_email_in_source": True},
        },
        "search": {"total_results": 9, "non_linkedin_results": 3, "sample": ["private-result"]},
        "matching": {"matched_jobs": 2, "processed_jobs": 3, "top_match": {"url": "secret-url"}},
        "apply": {"attempted": 1, "successful": False, "attempts": [{"error": "private-message"}]},
        "passed": False,
        "error": "private-message",
    }
    result = public_resume_scenario_report(source)
    assert result["parse"]["skills_count"] == 14
    assert result["parse"]["checks"]["quality_ok"] is True
    assert result["search"] == {"total_results": 9, "non_linkedin_results": 3}
    assert result["matching"] == {"matched_jobs": 2, "processed_jobs": 3}
    assert result["apply"] == {"attempted": 1, "successful": False}
    assert result["error_present"] and not result["passed"]
    assert source["parse"]["email"] == "candidate@example.com"
    for sensitive in ["candidate@example.com", "private-user", "candidate.pdf", "private-result", "private-message", "secret-url", "Test Candidate", "personal-profile"]:
        assert sensitive not in str(result)


def test_public_qa_report_rejects_non_numeric_metrics_and_raw_timestamp():
    result = public_resume_scenario_report({"generated_at": "candidate@example.com", "parse": {"skills_count": "private", "checks": {"quality_ok": True}}, "passed": True})
    assert "generated_at" not in result
    assert "skills_count" not in result["parse"]
    assert result["parse"]["checks"] == {"quality_ok": True}
