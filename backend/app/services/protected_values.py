"""Extraction of values that must survive a rewrite unchanged.

The extractor scans the *original* text before it is sent to the model and
returns concrete literals (URLs, numbers, dates, identifiers, code blocks)
together with the preservation category that controls them. After the model
answers, `app.services.validator` checks that the values whose category is
still enabled are present in the rewritten text.

Proper names are deliberately not extracted: reliable name detection needs an
NER model, and a naive "capitalised word" heuristic produces so many false
positives that every rewrite would raise a warning. The `preserve.names`
setting is still honoured through the prompt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

# Categories mirror the boolean fields on `PreserveOptions`.
Category = str

MAX_PROTECTED_VALUES = 200

MONTHS = (
    "January|February|March|April|May|June|July|August|September|October|"
    "November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec"
)

# Ordered: earlier patterns win over later ones on overlapping spans.
_PATTERNS: tuple[tuple[Category, re.Pattern[str]], ...] = (
    # Fenced and inline code.
    ("code_blocks", re.compile(r"```.*?```", re.DOTALL)),
    ("code_blocks", re.compile(r"(?<!`)`[^`\n]+`(?!`)")),
    # Links and addresses.
    ("urls", re.compile(r"\bhttps?://[^\s<>\"')\]]+", re.IGNORECASE)),
    ("urls", re.compile(r"\bwww\.[^\s<>\"')\]]+", re.IGNORECASE)),
    ("urls", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    # Dates: "August 18, 2026" / "18 August 2026" / 2026-08-18 / 08/18/2026.
    ("dates", re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}\b", re.IGNORECASE)),
    ("dates", re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\.?,?\s+\d{{4}}\b", re.IGNORECASE)),
    ("dates", re.compile(rf"\b(?:{MONTHS})\.?\s+\d{{4}}\b", re.IGNORECASE)),
    ("dates", re.compile(r"\b\d{4}-\d{2}-\d{2}\b")),
    ("dates", re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")),
    # Semantic versions, with or without a leading "v".
    ("numbers", re.compile(r"\bv?\d+\.\d+(?:\.\d+)+(?:-[0-9A-Za-z.]+)?\b")),
    # Currency amounts, either symbol-first or code-suffixed.
    ("numbers", re.compile(r"[$€£¥]\s?\d[\d,.]*\s?(?:[KMB]|million|billion|trillion)?\b", re.IGNORECASE)),
    ("numbers", re.compile(r"\b\d[\d,.]*\s?(?:USD|EUR|GBP|JPY|CAD|AUD|CHF|MXN)\b")),
    # Percentages and plain quantities (with optional unit suffix).
    ("numbers", re.compile(r"\b\d[\d,]*(?:\.\d+)?\s?%")),
    # Technical identifiers. Hyphenated words only count when a segment carries a
    # digit, so ordinary prose ("well-known", "long-term") is left alone.
    ("technical_terms", re.compile(r"\b[A-Za-z][A-Za-z0-9]*(?:[-][A-Za-z0-9]*\d[A-Za-z0-9]*)+\b")),
    ("technical_terms", re.compile(r"\b[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+\b")),
    ("technical_terms", re.compile(r"\b\w+\.(?:py|ts|tsx|js|jsx|json|yaml|yml|toml|sh|sql|go|rs|rb|java|css|html|md)\b")),
    ("technical_terms", re.compile(r"\b[A-Z][A-Z0-9]{2,}\b")),
    # Bare numbers last so the more specific patterns above claim their spans.
    ("numbers", re.compile(r"\b\d[\d,]*(?:\.\d+)?\b")),
)

# Identifier-shaped words that are ordinary English, not values worth pinning.
_TECHNICAL_STOPWORDS = frozenset({"e-mail", "e_mail", "co-founder", "well-known", "long-term", "short-term"})


@dataclass(frozen=True)
class ProtectedValue:
    value: str
    category: Category


def extract_protected_values(text: str) -> list[ProtectedValue]:
    """Return the distinct protected literals found in `text`, in reading order."""

    claimed: list[tuple[int, int]] = []
    found: list[tuple[int, ProtectedValue]] = []
    seen: set[tuple[str, Category]] = set()

    for category, pattern in _PATTERNS:
        for match in pattern.finditer(text):
            start, end = match.span()
            if _overlaps(start, end, claimed):
                continue
            value = match.group(0).strip().strip(".,;:")
            if not value or not _is_meaningful(value, category):
                continue
            claimed.append((start, end))
            key = (value, category)
            if key in seen:
                continue
            seen.add(key)
            found.append((start, ProtectedValue(value=value, category=category)))

    found.sort(key=lambda item: item[0])
    return [value for _, value in found[:MAX_PROTECTED_VALUES]]


def filter_by_enabled(
    values: Iterable[ProtectedValue],
    enabled_categories: set[Category],
) -> list[ProtectedValue]:
    """Keep only the values whose preservation category is switched on."""

    return [value for value in values if value.category in enabled_categories]


def _overlaps(start: int, end: int, claimed: list[tuple[int, int]]) -> bool:
    return any(start < c_end and c_start < end for c_start, c_end in claimed)


def _is_meaningful(value: str, category: Category) -> bool:
    if category == "technical_terms":
        return value.lower() not in _TECHNICAL_STOPWORDS and any(ch.isalpha() for ch in value)
    if category == "numbers":
        return any(ch.isdigit() for ch in value)
    return True
