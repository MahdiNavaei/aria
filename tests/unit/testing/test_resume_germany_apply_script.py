from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path("scripts/e2e/run_resume_germany_apply_scenario.py")
SPEC = importlib.util.spec_from_file_location("resume_germany_apply_scenario", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules["resume_germany_apply_scenario"] = MODULE
SPEC.loader.exec_module(MODULE)


def test_normalize_search_term_prefers_headline() -> None:
    term = MODULE._normalize_search_term("Former Senior AI/ML Engineer | GenAI", ["Python"])
    assert term == "Senior AI/ML Engineer"


def test_normalize_search_term_falls_back_to_skill() -> None:
    term = MODULE._normalize_search_term(None, ["Python"])
    assert term == "Python Engineer"


def test_build_search_terms_dedupes_and_includes_defaults() -> None:
    terms = MODULE._build_search_terms("Former Senior AI/ML Engineer", ["Python", "FastAPI"])
    assert terms[0] == "Senior AI/ML Engineer"
    assert "Machine Learning Engineer" in terms
    assert "AI Engineer" in terms
    assert len(terms) == len(set(term.casefold() for term in terms))


def test_normalize_rows_filters_placeholder_and_linkedin() -> None:
    rows = MODULE._normalize_rows(
        [
            {
                "title": "ML Engineer",
                "company": "Acme",
                "location": "Berlin",
                "url": "https://de.indeed.com/rc/clk?jk=valid123",
                "description": "Great role",
                "source": "indeed",
            },
            {
                "title": "Placeholder",
                "url": "https://de.indeed.com/viewjob?jk=123456789abcdef0",
            },
            {
                "title": "LinkedIn role",
                "url": "https://www.linkedin.com/jobs/view/123",
            },
            {
                "title": "ML Engineer",
                "company": "Acme",
                "location": "Berlin",
                "url": "https://de.indeed.com/rc/clk?jk=valid123",
                "description": "duplicate",
                "source": "indeed",
            },
        ],
    )
    assert len(rows) == 1
    assert rows[0]["url"] == "https://de.indeed.com/rc/clk?jk=valid123"


def test_domain_from_url_extracts_host() -> None:
    domain = MODULE._domain_from_url("https://de.indeed.com/viewjob?jk=123")
    assert domain == "de.indeed.com"
