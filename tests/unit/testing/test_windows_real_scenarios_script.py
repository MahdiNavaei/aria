from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

MODULE_PATH = Path("scripts/e2e/run_windows_real_world_scenarios.py")
SPEC = importlib.util.spec_from_file_location("windows_real_scenarios", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules["windows_real_scenarios"] = MODULE
SPEC.loader.exec_module(MODULE)


def test_frozen_runner_hash_and_legacy_default_are_unchanged() -> None:
    manifest = json.loads(Path("config/scenario_hashes.json").read_text(encoding="utf-8"))
    frozen_path = Path("scripts/e2e/run_windows_real_world_scenarios.py")
    expected = manifest["scripts/e2e/run_windows_real_world_scenarios.py"]
    assert hashlib.sha256(frozen_path.read_bytes()).hexdigest() == expected
    assert MODULE._default_output_dir().name == "WorkFinderScenarioOutputs"


def test_supported_launcher_uses_aria_default_and_honors_overrides(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("pathlib.Path.home", lambda: tmp_path)
    from scripts.e2e.run_aria_windows_scenarios import build_command

    default = build_command([])
    assert default[-2:] == ["--output-dir", str(tmp_path / "Desktop" / "ARIAScenarioOutputs")]
    assert build_command(["--output-dir", "/tmp/custom"])[-2:] == ["--output-dir", "/tmp/custom"]
    assert build_command(["--output-dir=/tmp/equal"])[-1] == "--output-dir=/tmp/equal"


def test_extract_json_object_parses_embedded_payload() -> None:
    text = "prefix {\"persian\": [\"a\"], \"english\": [\"b\"]} suffix"
    payload = MODULE._extract_json_object(text)
    assert payload is not None
    assert payload["persian"] == ["a"]


def test_normalize_lines_handles_string_and_list() -> None:
    assert MODULE._normalize_lines("a\n\n b ") == ["a", "b"]
    assert MODULE._normalize_lines(["x", " ", "y"]) == ["x", "y"]


def test_is_samsung_name_supports_english_and_persian() -> None:
    assert MODULE._is_samsung_name("Samsung Galaxy A55")
    assert MODULE._is_samsung_name(
        "\u06af\u0648\u0634\u06cc \u0633\u0627\u0645\u0633\u0648\u0646\u06af \u0645\u062f\u0644 A55",
    )
    assert not MODULE._is_samsung_name("Apple iPhone")


def test_merge_offer_rows_dedupes_same_offer() -> None:
    base = [
        {
            "name": "n",
            "seller_name": "Seller A",
            "discount": "no",
            "price_with_discount": "100,000",
            "price_without_discount": "100,000",
            "url": "https://example.com/p/1",
        },
    ]
    incoming = [
        {
            "name": "n",
            "seller_name": "Seller A",
            "discount": "no",
            "price_with_discount": "100,000",
            "price_without_discount": "100,000",
            "url": "https://example.com/p/1",
        },
    ]
    merged = MODULE._merge_offer_rows(base, incoming)
    assert len(merged) == 1


def test_pick_best_target_link_uses_query_overlap() -> None:
    links = [
        {"href": "https://shop.example.com/blog/phones", "text": "phone news"},
        {
            "href": "https://shop.example.com/product/galaxy-s25-ultra-256",
            "text": "Samsung Galaxy S25 Ultra 256",
        },
    ]
    chosen = MODULE._pick_best_target_link(
        "Samsung Galaxy S25 Ultra 256",
        links,
        current_host="shop.example.com",
    )
    assert chosen.endswith("/product/galaxy-s25-ultra-256")


def test_looks_like_detail_url_detects_product_patterns() -> None:
    assert MODULE._looks_like_detail_url("https://shop.example.com/product/123")
    assert MODULE._looks_like_detail_url("https://shop.example.com/p/item-88")
    assert not MODULE._looks_like_detail_url("https://shop.example.com/search?q=phone")


def test_is_url_relevant_to_target_uses_overlap() -> None:
    target = "Samsung Galaxy S25 Ultra 256"
    assert MODULE._is_url_relevant_to_target(
        "https://shop.example.com/product/samsung-galaxy-s25-ultra-256",
        target,
    )
    assert not MODULE._is_url_relevant_to_target(
        "https://shop.example.com/product/samsung-galaxy-s23-fe-case",
        target,
    )


def test_record_learning_event_writes_logs(tmp_path: Path) -> None:
    original_dataset = MODULE.LEARNING_FEEDBACK_PATH
    try:
        MODULE.LEARNING_FEEDBACK_PATH = tmp_path / "feedback" / "dataset.jsonl"
        result = MODULE._record_learning_event(
            output_dir=tmp_path / "run",
            scenario_name="scenario_2_digikala_seller_offers_excel",
            instruction="extract offers",
            success=True,
            attempts=[{"attempt": 1, "agent_success": True}],
            rows=[
                {
                    "name": "n",
                    "seller_name": "Seller A",
                    "discount": "no",
                    "price_with_discount": "100,000",
                    "price_without_discount": "100,000",
                    "url": "https://example.com/p/1",
                },
            ],
        )
        assert Path(result["scenario_log"]).exists()
        assert Path(result["feedback_dataset"]).exists()
    finally:
        MODULE.LEARNING_FEEDBACK_PATH = original_dataset
