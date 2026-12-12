"""Score a similarity scorer against labelled pairs: confusion matrix, precision, recall, F1.

Rules that keep it honest:
- A result is only reported as a number when the data is sufficient (enough cases overall and
  in each class). Otherwise every rate is None and the report says INSUFFICIENT_DATA.
- The report names its dataset and version, the algorithm and the threshold, so a number can
  always be traced to what produced it.
- A zero denominator is None, never 0 or 100%.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain.normalization import normalize_name
from app.domain.similarity import ALGORITHM, similarity

MIN_CASES = 30
MIN_PER_CLASS = 10
INSUFFICIENT = "INSUFFICIENT_DATA"
EVALUATED = "EVALUATED"


@dataclass(frozen=True)
class LabelledPair:
    case_id: str
    a: str
    b: str
    same_entity: bool  # the label: do the two names refer to the same vendor?
    scenario: str


@dataclass(frozen=True)
class Dataset:
    name: str
    version: str
    origin: str  # e.g. "synthetic, hand-authored"; never claim real-world coverage
    pairs: tuple[LabelledPair, ...]


@dataclass(frozen=True)
class Confusion:
    tp: int = 0
    fp: int = 0
    tn: int = 0
    fn: int = 0

    @property
    def total(self) -> int:
        return self.tp + self.fp + self.tn + self.fn


@dataclass(frozen=True)
class Report:
    status: str  # EVALUATED | INSUFFICIENT_DATA
    dataset: str
    dataset_version: str
    dataset_origin: str
    algorithm: str
    threshold: str
    cases: int
    positives: int
    negatives: int
    confusion: Confusion
    precision: str | None
    recall: str | None
    f1: str | None
    by_scenario: tuple[tuple[str, int, int], ...]  # (scenario, correct, total)
    errors: tuple[str, ...]  # case ids the scorer got wrong (for inspection)
    note: str


def _rate(num: int, den: int) -> str | None:
    if den == 0:
        return None
    return str((Decimal(num) / Decimal(den)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _f1(p: str | None, r: str | None) -> str | None:
    if p is None or r is None or Decimal(p) + Decimal(r) == 0:
        return None
    pd, rd = Decimal(p), Decimal(r)
    return str((2 * pd * rd / (pd + rd)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def default_scorer(a: str, b: str) -> Decimal:
    """The production path: names are normalized, then scored (same as the matching cascade)."""
    return similarity(normalize_name(a), normalize_name(b))


def evaluate(
    dataset: Dataset,
    threshold: Decimal,
    scorer: Callable[[str, str], Decimal] = default_scorer,
    algorithm: str = ALGORITHM,
) -> Report:
    tp = fp = tn = fn = 0
    scen: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    errors: list[str] = []
    for p in dataset.pairs:
        predicted = scorer(p.a, p.b) >= threshold
        ok = predicted == p.same_entity
        tp += predicted and p.same_entity
        fp += predicted and not p.same_entity
        tn += (not predicted) and not p.same_entity
        fn += (not predicted) and p.same_entity
        scen[p.scenario][1] += 1
        scen[p.scenario][0] += ok
        if not ok:
            errors.append(p.case_id)
    pos = sum(p.same_entity for p in dataset.pairs)
    neg = len(dataset.pairs) - pos
    enough = len(dataset.pairs) >= MIN_CASES and pos >= MIN_PER_CLASS and neg >= MIN_PER_CLASS
    prec = _rate(tp, tp + fp) if enough else None
    rec = _rate(tp, tp + fn) if enough else None
    note = (
        f"Scored on {len(dataset.pairs)} {dataset.origin} pairs. This measures the scorer on "
        "this set only, not accuracy on real vendor data."
        if enough
        else f"INSUFFICIENT DATA: need at least {MIN_CASES} cases and {MIN_PER_CLASS} per class "
        f"(have {len(dataset.pairs)}: {pos} same, {neg} different). No rate is reported."
    )
    return Report(
        status=EVALUATED if enough else INSUFFICIENT,
        dataset=dataset.name, dataset_version=dataset.version, dataset_origin=dataset.origin,
        algorithm=algorithm, threshold=str(threshold), cases=len(dataset.pairs),
        positives=pos, negatives=neg, confusion=Confusion(tp, fp, tn, fn),
        precision=prec, recall=rec, f1=_f1(prec, rec),
        by_scenario=tuple((k, v[0], v[1]) for k, v in sorted(scen.items())),
        errors=tuple(errors), note=note,
    )  # fmt: skip
