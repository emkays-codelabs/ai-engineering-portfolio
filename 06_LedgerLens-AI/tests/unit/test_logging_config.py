"""Structured logging: one JSON object per line, extra fields kept, no crash on repeat setup."""

from __future__ import annotations

import json
import logging

from app.logging_config import JsonFormatter, configure_logging


def test_json_formatter_includes_extra_fields() -> None:
    record = logging.LogRecord("t", logging.INFO, __file__, 1, "loaded %s", ("x",), None)
    record.run_id = "run-1"
    data = json.loads(JsonFormatter().format(record))
    assert data["message"] == "loaded x"
    assert data["level"] == "INFO"
    assert data["run_id"] == "run-1"


def test_configure_logging_is_idempotent() -> None:
    configure_logging("DEBUG")
    configure_logging("INFO")
    root = logging.getLogger()
    assert len(root.handlers) == 1
    assert root.level == logging.INFO
