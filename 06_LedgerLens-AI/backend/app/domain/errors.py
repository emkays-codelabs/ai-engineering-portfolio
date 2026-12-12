"""Domain errors the API maps to HTTP statuses.

They subclass `ValueError` / `LookupError` so existing callers (the CLI) keep working. The API maps
only these two to 404 and 409; any other `ValueError` is a bug and answers 500 instead of being
reported to the user as a rule violation.
"""

from __future__ import annotations


class RuleViolation(ValueError):
    """A request that is well formed but not allowed in the current state (HTTP 409)."""


class NotFound(LookupError):
    """A run, finding or match that does not exist (HTTP 404)."""
