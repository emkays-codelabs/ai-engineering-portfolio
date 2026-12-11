"""Shared Pydantic types. `Money` and `NonNegativeMoney` refuse float input."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator, Field

from app.domain.money import to_money

Money = Annotated[Decimal, BeforeValidator(to_money)]
NonNegativeMoney = Annotated[Decimal, BeforeValidator(to_money), Field(ge=0)]
