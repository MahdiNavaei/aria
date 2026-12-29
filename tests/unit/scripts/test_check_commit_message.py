"""Tests for the local Conventional Commit hook."""

from __future__ import annotations

from scripts.ci.check_commit_message import validate_message

CONFIG = {
    "rules": {
        "type-enum": [
            2,
            "always",
            ["feat", "fix", "docs", "style", "refactor", "test", "chore", "ci"],
        ],
        "scope-enum": [
            2,
            "always",
            ["core", "brain", "eye", "hand", "memory", "ui", "api", "config"],
        ],
    },
}


def test_accepts_configured_scoped_commit() -> None:
    assert validate_message("feat(core): add the base configuration loader", CONFIG) == []


def test_rejects_unconfigured_type_and_scope() -> None:
    assert validate_message("build(database): update indexes", CONFIG) == [
        "unsupported commit type: build",
        "unsupported commit scope: database",
    ]


def test_rejects_non_conventional_subject_and_period() -> None:
    assert validate_message("Add the configuration loader.", CONFIG) == [
        "header must use type(scope): subject Conventional Commit syntax",
    ]
    assert validate_message("fix(ui): handle missing state.", CONFIG) == [
        "commit subject must not end with a period",
    ]
    assert validate_message("fix(ui): Handle missing state", CONFIG) == [
        "commit subject must not use sentence case",
    ]


def test_rejects_header_too_long_and_body_without_separator() -> None:
    long_header = "fix(ui): " + ("a" * 64)
    assert validate_message(long_header, CONFIG) == [
        "commit header must not exceed 72 characters",
    ]
    assert validate_message("fix(ui): update state\nbody without blank line", CONFIG) == [
        "commit body must be separated from the header by a blank line",
    ]
    assert validate_message("fix(ui): update state\n\nbody separated correctly", CONFIG) == []
