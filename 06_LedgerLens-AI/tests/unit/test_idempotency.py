"""Pure idempotency helpers (docs/LLD.md section 6 and 10.2)."""

from datetime import date
from decimal import Decimal

import pytest

from app.domain.idempotency import exception_fingerprint, input_fingerprint, record_hash

P1, P2 = date(2026, 4, 1), date(2026, 4, 30)


def test_fingerprint_ignores_source_order_and_duplicates():
    a = exception_fingerprint("OVERPAYMENT", ["TXN-001", "TXN-010", "INV-101"], P1, P2)
    b = exception_fingerprint("OVERPAYMENT", ["INV-101", "TXN-010", "TXN-001", "TXN-001"], P1, P2)
    assert a == b and len(a) == 64


def test_fingerprint_changes_with_type_sources_or_period():
    base = exception_fingerprint("OVERPAYMENT", ["INV-101"], P1, P2)
    assert base != exception_fingerprint("DUPLICATE_PAYMENT_CANDIDATE", ["INV-101"], P1, P2)
    assert base != exception_fingerprint("OVERPAYMENT", ["INV-102"], P1, P2)
    assert base != exception_fingerprint("OVERPAYMENT", ["INV-101"], P1, date(2026, 5, 31))


def test_input_fingerprint_is_order_independent():
    assert input_fingerprint(["b", "a"], P1, P2) == input_fingerprint(["a", "b"], P1, P2)


def test_record_hash_is_stable_and_normalizes_money():
    one = record_hash({"amount": Decimal("118000"), "ref": "INV-101", "date": P1})
    two = record_hash({"date": P1, "ref": "INV-101", "amount": Decimal("118000.00")})
    assert one == two


def test_record_hash_detects_content_change():
    assert record_hash({"amount": Decimal("1.00")}) != record_hash({"amount": Decimal("1.01")})


def test_record_hash_rejects_float_money():
    with pytest.raises(TypeError):
        record_hash({"amount": 118000.0})
