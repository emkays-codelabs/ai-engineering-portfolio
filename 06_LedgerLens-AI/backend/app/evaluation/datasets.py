"""Labelled vendor-name pairs for the similarity evaluation.

SYNTHETIC and hand-authored: the labels are the author's judgement of "same vendor or not", the
names are invented, and the set includes hard negatives on purpose so the report is not
flattering. It is not the supplied sample and says nothing about real vendor data. Change a case
only by bumping `VERSION`.
"""

from __future__ import annotations

from app.evaluation.harness import Dataset, LabelledPair

VERSION = "synthetic-v1"

_SAME = {
    "typo": [
        ("Acme Traders", "Acme Trader"), ("Globex Corporation", "Globex Corporaton"),
        ("Bluewave Logistics", "Bluwave Logistics"), ("Northwind Stationers", "Northwnd Stationers"),
        ("Orbit Software Services", "Orbit Software Servcies"), ("Helix Packaging", "Helix Pakaging"),
    ],
    "word_order": [
        ("Tata Consultancy", "Consultancy Tata"), ("Kumar Raj Associates", "Raj Kumar Associates"),
        ("Delta Freight Lines", "Freight Lines Delta"), ("Metro Office Supplies", "Office Supplies Metro"),
        ("Zenith Medical Labs", "Medical Labs Zenith"),
    ],
    "legal_suffix": [
        ("Acme Traders Pvt Ltd", "Acme Traders"), ("Bluewave Logistics Private Limited", "Bluewave Logistics"),
        ("Globex Corp", "Globex Corporation"), ("Helix Packaging LLP", "Helix Packaging"),
        ("Orbit Software Services Pvt. Ltd.", "Orbit Software Services"), ("Delta Freight Lines Ltd", "Delta Freight Lines"),
    ],
    "case_punctuation": [
        ("ACME TRADERS", "acme traders"), ("Northwind Stationers", "NORTHWIND-STATIONERS"),
        ("Metro Office Supplies", "M/s Metro Office Supplies"), ("Zenith Medical Labs", "Zenith  Medical  Labs."),
    ],
}  # fmt: skip
_DIFFERENT = {
    "similar_but_distinct": [
        ("Acme Traders", "Acme Textiles"), ("Bluewave Logistics", "Bluewave Laboratories"),
        ("Globex Corporation", "Globex Consulting"), ("Orbit Software Services", "Orbit Hardware Services"),
        ("Helix Packaging", "Helix Plastics"), ("Delta Freight Lines", "Delta Fashion Lines"),
        ("Metro Office Supplies", "Metro Office Furniture"), ("Zenith Medical Labs", "Zenith Medical Stores"),
        ("Kumar Raj Associates", "Kumar Rao Associates"), ("Sharma Electricals", "Sharma Electronics"),
        ("Northwind Stationers", "Northwind Stations"),
    ],
    "unrelated": [
        ("Acme Traders", "Zenith Medical Labs"), ("Globex Corporation", "Northwind Stationers"),
        ("Bluewave Logistics", "Helix Packaging"), ("Orbit Software Services", "Delta Freight Lines"),
        ("Metro Office Supplies", "Tata Consultancy"), ("Kumar Raj Associates", "Globex Corporation"),
        ("Sharma Electricals", "Bluewave Logistics"), ("Zenith Medical Labs", "Orbit Software Services"),
        ("Helix Packaging", "Metro Office Supplies"), ("Delta Freight Lines", "Acme Traders"),
        ("Northwind Stationers", "Sharma Electricals"),
    ],
}  # fmt: skip


def _pairs() -> tuple[LabelledPair, ...]:
    out: list[LabelledPair] = []
    for same, groups in ((True, _SAME), (False, _DIFFERENT)):
        for scenario, rows in groups.items():
            for a, b in rows:
                out.append(LabelledPair(f"V{len(out) + 1:03d}", a, b, same, scenario))
    return tuple(out)


VENDOR_NAMES = Dataset("vendor-name-pairs", VERSION, "synthetic, hand-authored", _pairs())


def supplied_sample_labels() -> Dataset:
    """The supplied sample has about a dozen transactions and no labelled name pairs, so any
    evaluation on it is INSUFFICIENT_DATA by construction. Kept so the report says so out loud."""
    return Dataset("supplied-sample", "n/a", "supplied sample (12 transactions)", ())
