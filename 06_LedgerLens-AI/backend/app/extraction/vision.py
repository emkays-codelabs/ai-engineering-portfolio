"""EURI Vision extraction: not integrated (input contract unverified; ADR-14).

DOCUVISION already reports `VISION_NOT_VERIFIED` and routes failed pages to human review.
"""

from __future__ import annotations

from pathlib import Path

from app.llm.base import CapabilityNotVerified


def extract_with_vision(path: Path, page: int) -> None:
    raise CapabilityNotVerified("EURI Vision input format is unverified and not integrated")
