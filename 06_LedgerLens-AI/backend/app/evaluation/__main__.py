"""`python -m app.evaluation`: print the similarity evaluation as JSON."""

from __future__ import annotations

import dataclasses
import json
from decimal import Decimal

from app.evaluation.datasets import VENDOR_NAMES, supplied_sample_labels
from app.evaluation.harness import evaluate

if __name__ == "__main__":
    threshold = Decimal("0.85")
    for ds in (VENDOR_NAMES, supplied_sample_labels()):
        print(json.dumps(dataclasses.asdict(evaluate(ds, threshold)), indent=2))
