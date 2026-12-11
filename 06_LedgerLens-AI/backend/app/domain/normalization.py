"""Name and reference normalization (docs/LLD.md section 5.1). Deterministic and tested."""

from __future__ import annotations

import re
import unicodedata

_NON_ALNUM = re.compile(r"[^A-Z0-9]")
_SPACES = re.compile(r"\s+")


def normalize_name(name: str | None) -> str:
    """NFKC, uppercase, non-alphanumerics to spaces, collapse whitespace, trim."""
    text = unicodedata.normalize("NFKC", name or "").upper()
    return _SPACES.sub(" ", _NON_ALNUM.sub(" ", text)).strip()


def normalize_reference(reference: str | None) -> str:
    """Uppercase and trim; punctuation is kept (`INV-101` stays `INV-101`)."""
    return (reference or "").upper().strip()


def reference_key(reference: str | None) -> str:
    """For fuzzy comparison only: also drop non-alphanumerics (`INV-101` -> `INV101`)."""
    return _NON_ALNUM.sub("", normalize_reference(reference))
