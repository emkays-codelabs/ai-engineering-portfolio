"""T-04: Pydantic rejects a missing required field, a negative amount and a bad direction."""

from __future__ import annotations

import pytest
import supplied_data as sd
from pydantic import ValidationError

from app.schemas.records import BankTransaction, Invoice


def txn_dict():
    return sd.TRANSACTIONS[0].model_dump(mode="json")


def invoice_dict():
    return sd.INVOICES[0].model_dump(mode="json")


def test_the_supplied_records_round_trip():
    assert BankTransaction.model_validate(txn_dict()) == sd.TRANSACTIONS[0]
    assert Invoice.model_validate(invoice_dict()) == sd.INVOICES[0]


@pytest.mark.parametrize(
    "field", ["transaction_id", "transaction_date", "direction", "amount", "source"]
)
def test_a_missing_required_transaction_field_is_rejected(field):
    data = txn_dict()
    del data[field]
    with pytest.raises(ValidationError):
        BankTransaction.model_validate(data)


@pytest.mark.parametrize("amount", ["-1.00", "12.345", "NaN", "abc", 1.5])
def test_bad_amounts_are_rejected(amount):
    with pytest.raises(ValidationError):
        BankTransaction.model_validate({**txn_dict(), "amount": amount})
    with pytest.raises(ValidationError):
        Invoice.model_validate({**invoice_dict(), "cgst": amount})


@pytest.mark.parametrize("direction", ["DEBIT", "dr", "", "XX"])
def test_a_bad_direction_is_rejected(direction):
    with pytest.raises(ValidationError):
        BankTransaction.model_validate({**txn_dict(), "direction": direction})


def test_an_unknown_field_is_rejected():
    with pytest.raises(ValidationError):
        Invoice.model_validate({**invoice_dict(), "discount": "1.00"})
