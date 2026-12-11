"""Stable keys for idempotent writes (docs/LLD.md section 10.2). Pure functions, no I/O."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from datetime import date
from decimal import Decimal
from typing import Any


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def exception_fingerprint(
    exception_type: str, source_ids: Iterable[str], period_start: date, period_end: date
) -> str:
    """`sha256(type | sorted source ids | period_start | period_end)`; one finding, one row."""
    ids = ",".join(sorted(set(source_ids)))
    return sha256_hex(
        "|".join([exception_type, ids, period_start.isoformat(), period_end.isoformat()])
    )


def input_fingerprint(file_hashes: Iterable[str], period_start: date, period_end: date) -> str:
    """Identifies a run's inputs: sorted file hashes plus the period."""
    return sha256_hex(
        "|".join([",".join(sorted(file_hashes)), period_start.isoformat(), period_end.isoformat()])
    )


def _canonical(value: Any) -> Any:
    if isinstance(value, float):
        raise TypeError("float is not allowed in a record hash; use Decimal or str")
    if isinstance(value, Decimal):
        return format(value.quantize(Decimal("0.01")), "f")
    if isinstance(value, date):
        return value.isoformat()
    return value


def record_hash(fields: Mapping[str, Any]) -> str:
    """Hash of normalized content; a differing hash under the same key is a DATA_CONFLICT."""
    canonical = {key: _canonical(val) for key, val in sorted(fields.items())}
    return sha256_hex(json.dumps(canonical, sort_keys=True, separators=(",", ":")))
