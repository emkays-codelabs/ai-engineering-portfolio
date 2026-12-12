"""ADR-18: RapidFuzz scorer with provenance, and the evaluation harness (pure, no database)."""

from __future__ import annotations

from decimal import Decimal

from app.domain.similarity import ALGORITHM, band_for, score, similarity, within_one_edit
from app.evaluation.datasets import VENDOR_NAMES, VERSION, supplied_sample_labels
from app.evaluation.harness import (
    EVALUATED,
    INSUFFICIENT,
    Dataset,
    LabelledPair,
    evaluate,
)  # fmt: skip

D = Decimal
T = D("0.85")


def test_similarity_is_a_decimal_in_range_and_symmetric_for_identical_text():
    assert similarity("ACME TRADERS", "ACME TRADERS") == D("1")
    assert similarity("ABC", "XYZ") == D("0")
    v = similarity("ACME TRADERS", "ACME TRADER")
    assert isinstance(v, Decimal) and D("0.9") < v < D("1")


def test_word_order_is_recognised_but_unrelated_names_are_not():
    assert similarity("TATA CONSULTANCY", "CONSULTANCY TATA") == D("1")  # token order ignored
    assert similarity("GLOBEX CORPORATION", "NORTHWIND STATIONERS") < D("0.5")


def test_score_carries_algorithm_and_a_confidence_band():
    s = score("SUNRISE SUPPLIES", "SUNRISE SUPPLIERS", T)
    assert s.algorithm == ALGORITHM and "rapidfuzz" in s.algorithm
    assert (
        s.band == "HIGH" and band_for(D("0.90"), T) == "MEDIUM" and band_for(D("0.5"), T) == "LOW"
    )
    assert band_for(D("0.85"), T) == "MEDIUM" and band_for(D("0.95"), T) == "HIGH"  # boundaries


def test_one_edit_helper_is_unchanged():
    assert within_one_edit("INV-101", "INV-1O1") and not within_one_edit("INV-101", "INV-202")


def test_harness_reports_the_synthetic_set_with_its_provenance_and_its_errors():
    r = evaluate(VENDOR_NAMES, T)
    assert (
        r.status == EVALUATED and r.dataset_version == VERSION and "synthetic" in r.dataset_origin
    )
    c = r.confusion
    assert c.total == r.cases == 43 and (c.tp, c.fp, c.tn, c.fn) == (18, 3, 19, 3)
    assert (r.precision, r.recall, r.f1) == ("0.8571", "0.8571", "0.8571")
    assert len(r.errors) == c.fp + c.fn  # every wrong call is listed for inspection
    assert "not accuracy on real vendor data" in r.note
    by = {k: (ok, n) for k, ok, n in r.by_scenario}
    assert (
        by["unrelated"] == (11, 11) and by["legal_suffix"][0] < by["legal_suffix"][1]
    )  # honest gap


def test_too_little_data_gives_insufficient_data_and_no_rate():
    sample = supplied_sample_labels()
    r = evaluate(sample, T)
    assert r.status == INSUFFICIENT and r.precision is None and r.recall is None and r.f1 is None
    assert "INSUFFICIENT DATA" in r.note
    twelve = Dataset("x", "1", "synthetic", tuple(
        LabelledPair(f"{i}", "A B", "A B", i % 2 == 0, "s") for i in range(12)))  # fmt: skip
    t = evaluate(twelve, T)
    assert t.status == INSUFFICIENT and t.f1 is None and t.cases == 12


def test_class_imbalance_is_also_insufficient():
    pairs = tuple(LabelledPair(str(i), "A", "A", True, "s") for i in range(35))
    r = evaluate(Dataset("x", "1", "synthetic", pairs), T)
    assert r.status == INSUFFICIENT and r.negatives == 0  # no negatives: precision means nothing


def test_a_scorer_that_never_matches_has_no_precision_not_zero():
    pairs = tuple(
        LabelledPair(str(i), "A", "B", i % 2 == 0, "s") for i in range(40))  # fmt: skip
    r = evaluate(Dataset("x", "1", "synthetic", pairs), T, scorer=lambda a, b: D("0"))
    assert r.status == EVALUATED and r.confusion.tp == 0 and r.confusion.fp == 0
    assert r.precision is None and r.recall == "0.0000" and r.f1 is None  # 0/0 is not 0 or 100%


def test_a_perfect_scorer_scores_one():
    pairs = tuple(
        LabelledPair(str(i), "A", "A" if i % 2 else "B", bool(i % 2), "s") for i in range(40)
    )
    r = evaluate(
        Dataset("x", "1", "synthetic", pairs), T, scorer=lambda a, b: D("1") if a == b else D("0")
    )
    assert (r.precision, r.recall, r.f1) == ("1.0000", "1.0000", "1.0000")


def test_dataset_labels_are_unique_and_balanced_enough():
    ids = [p.case_id for p in VENDOR_NAMES.pairs]
    assert len(ids) == len(set(ids))
    same = sum(p.same_entity for p in VENDOR_NAMES.pairs)
    assert same >= 10 and len(ids) - same >= 10
