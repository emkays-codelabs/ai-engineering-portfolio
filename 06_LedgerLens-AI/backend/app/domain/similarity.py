"""Text similarity as a `Decimal` ratio, with provenance and a confidence band (ADR-18).

Scores come from RapidFuzz: the larger of `fuzz.ratio` (character order) and
`fuzz.token_sort_ratio` (word order ignored, so "Tata Consultancy" matches "Consultancy Tata").
This is the only module where a binary float appears: RapidFuzz returns one. The score is a
non-monetary number, is converted to `Decimal` immediately and is never used in an amount.
`tests/unit/test_no_float_in_financial_paths.py` allows this module and no other.

A similarity score only ever nominates a CANDIDATE for human review. It never confirms a match.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from rapidfuzz import fuzz

ALGORITHM = "rapidfuzz max(ratio, token_sort_ratio)"
HIGH_BAND = Decimal("0.95")


@dataclass(frozen=True)
class SimilarityScore:
    """A score with where it came from and how much weight it deserves."""

    value: Decimal  # in [0, 1], 3 places
    algorithm: str
    band: str  # HIGH | MEDIUM | LOW relative to the matching threshold


def similarity(a: str, b: str) -> Decimal:
    """Similarity of two normalized strings in [0, 1], rounded to 3 places."""
    raw = max(fuzz.ratio(a, b), fuzz.token_sort_ratio(a, b))  # percent, float
    return Decimal(str(round(raw, 1))) / Decimal(100)


def band_for(value: Decimal, threshold: Decimal) -> str:
    if value >= HIGH_BAND:
        return "HIGH"
    return "MEDIUM" if value >= threshold else "LOW"


def score(a: str, b: str, threshold: Decimal) -> SimilarityScore:
    value = similarity(a, b)
    return SimilarityScore(value, ALGORITHM, band_for(value, threshold))


def within_one_edit(a: str, b: str) -> bool:
    """True when `a` and `b` differ by at most one insertion, deletion or substitution."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    i = j = 0
    skipped = False
    while i < len(short) and j < len(long_):
        if short[i] == long_[j]:
            i += 1
            j += 1
        elif skipped:
            return False
        else:
            skipped = True
            j += 1
    return True
