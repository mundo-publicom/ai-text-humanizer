"""Post-generation checks on the rewritten text."""

from __future__ import annotations

import re

from app.services.protected_values import ProtectedValue

_MONTH_PREFIXES = re.compile(r"\b([A-Za-z]{3})[a-z]*\b")
_DIGITS = re.compile(r"\d+")


def find_missing_values(
    rewritten: str,
    protected: list[ProtectedValue],
) -> list[ProtectedValue]:
    """Return the protected values that are no longer present in `rewritten`."""

    return [value for value in protected if not _is_present(value, rewritten)]


def _is_present(value: ProtectedValue, text: str) -> bool:
    literal = value.value
    if literal in text:
        return True

    if value.category == "technical_terms":
        return literal.lower() in text.lower()

    if value.category == "numbers":
        return _digits_of(literal) and _digits_of(literal) in _digits_of(text)

    if value.category == "dates":
        return _date_is_present(literal, text)

    return False


def _digits_of(text: str) -> str:
    return "".join(_DIGITS.findall(text))


def _date_is_present(literal: str, text: str) -> bool:
    """Accept a reformatted date as long as its parts all survive.

    "August 18, 2026" rewritten as "Aug. 18, 2026" or "18 August 2026" still
    carries the same fact, so only a genuinely lost component is reported.
    """

    numbers = _DIGITS.findall(literal)
    if not all(number in text for number in numbers):
        return False

    months = {match.group(1).lower() for match in _MONTH_PREFIXES.finditer(literal)}
    if not months:
        return True

    text_months = {match.group(1).lower() for match in _MONTH_PREFIXES.finditer(text)}
    return months.issubset(text_months)
