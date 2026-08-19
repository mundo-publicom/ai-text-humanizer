"""Extraction and validation of values that must survive the rewrite."""

from app.services.protected_values import extract_protected_values, filter_by_enabled
from app.services.validator import find_missing_values


def _values(text: str) -> set[str]:
    return {value.value for value in extract_protected_values(text)}


def test_extracts_versions_dates_and_identifiers():
    text = (
        "We deployed version 2.5.3 on August 18, 2026 using Google Cloud Run in us-central1."
    )
    found = _values(text)
    assert "2.5.3" in found
    assert "August 18, 2026" in found
    assert "us-central1" in found


def test_extracts_urls_and_email_addresses():
    text = "Read https://example.com/docs?v=2 or email support@example.com for help."
    found = _values(text)
    assert "https://example.com/docs?v=2" in found
    assert "support@example.com" in found


def test_extracts_numbers_currency_and_percentages():
    text = "Revenue grew 42% to $1,250,000 across 18 markets."
    found = _values(text)
    assert "42%" in found
    assert "$1,250,000" in found
    assert "18" in found


def test_extracts_code_blocks_and_inline_code():
    text = "Run `npm install` first.\n\n```py\nprint('hi')\n```\n"
    found = _values(text)
    assert "`npm install`" in found
    assert "```py\nprint('hi')\n```" in found


def test_ordinary_hyphenated_prose_is_not_treated_as_an_identifier():
    text = "This is a well-known, long-term, state-of-the-art approach."
    assert _values(text) == set()


def test_categories_can_be_filtered_by_the_preserve_settings():
    text = "Version 2.5.3 is documented at https://example.com/docs."
    values = extract_protected_values(text)
    urls_only = filter_by_enabled(values, {"urls"})
    assert [value.value for value in urls_only] == ["https://example.com/docs"]


def test_missing_number_is_detected():
    text = "We shipped 3 features to 1,250 users."
    values = extract_protected_values(text)
    missing = find_missing_values("We shipped several features to many users.", values)
    assert {value.value for value in missing} == {"3", "1,250"}


def test_present_numbers_are_not_reported_missing():
    text = "We shipped 3 features to 1,250 users."
    values = extract_protected_values(text)
    assert find_missing_values("3 features reached 1,250 users.", values) == []


def test_missing_url_is_detected():
    text = "Docs are at https://example.com/docs."
    values = extract_protected_values(text)
    missing = find_missing_values("Docs are available on our website.", values)
    assert [value.value for value in missing] == ["https://example.com/docs"]


def test_reformatted_date_is_accepted():
    values = extract_protected_values("Launched on August 18, 2026.")
    assert find_missing_values("The launch happened on 18 Aug 2026.", values) == []


def test_date_with_a_changed_year_is_reported_missing():
    values = extract_protected_values("Launched on August 18, 2026.")
    assert find_missing_values("The launch happened in August 2025.", values)
