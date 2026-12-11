"""Text similarity as a `Decimal` ratio.

This is the only module where a binary float appears: `difflib` returns one. The ratio is a
non-monetary score, is converted to `Decimal` immediately and is never used in an amount.
`tests/unit/test_no_float_in_financial_paths.py` allows this module and no other.
"""

from __future__ import annotations

from decimal import Decimal
from difflib import SequenceMatcher


def similarity(a: str, b: str) -> Decimal:
    """Similarity of two normalized strings in [0, 1], rounded to 3 places."""
    return Decimal(str(round(SequenceMatcher(None, a, b).ratio(), 3)))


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
