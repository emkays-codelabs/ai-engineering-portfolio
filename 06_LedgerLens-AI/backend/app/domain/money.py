"""Money helpers. Money is `Decimal` with two places, built from strings or ints, never float."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation

TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")
MAX_MONEY = Decimal(10) ** 16  # NUMERIC(18,2): at most 16 integer digits


def to_money(value: object) -> Decimal:
    """Convert `str`, `int` or `Decimal` to a two-place `Decimal`.

    Rejects `float` (binary rounding), `bool`, NaN/Infinity and values that carry more than two
    decimal places: a value is never silently rounded, because that would alter a source amount.
    """
    if isinstance(value, bool | float):
        raise ValueError("money must be a Decimal, int or str, never float or bool")
    if not isinstance(value, Decimal | int | str):
        raise ValueError(f"money cannot be built from {type(value).__name__}")
    try:
        amount = Decimal(value.strip() if isinstance(value, str) else value)
        if not amount.is_finite():
            raise ValueError("money must be finite")
        exponent = amount.as_tuple().exponent
        if isinstance(exponent, int) and exponent < -2:
            raise ValueError("money has more than two decimal places")
        if abs(amount) >= MAX_MONEY:
            raise ValueError("money exceeds NUMERIC(18,2)")
        return amount.quantize(TWO_PLACES)
    except InvalidOperation as exc:  # includes quantize overflow: never leak a raw decimal error
        raise ValueError(f"not a valid amount: {value!r}") from exc


def sum_money(values: Iterable[Decimal]) -> Decimal:
    """Exact sum; starts from `Decimal`, so no float can enter."""
    total = ZERO
    for value in values:
        total += value
    return total.quantize(TWO_PLACES)


def within(a: Decimal, b: Decimal, tolerance: Decimal) -> bool:
    """True when two amounts differ by no more than `tolerance`."""
    return abs(a - b) <= tolerance
