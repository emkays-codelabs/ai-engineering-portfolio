"""Typed extraction errors. `code` is one of the LLD section 1 error categories."""

from __future__ import annotations


class ExtractionError(Exception):
    """A document could not be read or accepted. Never carries document contents."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
