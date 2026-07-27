"""Structured logging for the Kazana platform."""

from __future__ import annotations

import logging
import sys
from datetime import datetime, timezone
from typing import Any

from pythonjsonlogger import jsonlogger


class KazanaLogFormatter(jsonlogger.JsonFormatter):
    """Structured JSON log formatter for machine-readable logs."""

    def add_fields(
        self,
        log_record: dict[str, Any],
        record: logging.LogRecord,
        message_dict: dict[str, Any],
    ) -> None:
        super().add_fields(log_record, record, message_dict)
        log_record["timestamp"] = datetime.now(timezone.utc).isoformat()
        log_record["service"] = getattr(record, "service", "kazana")
        log_record["environment"] = getattr(record, "environment", "development")
        if record.exc_info and record.exc_info[0]:
            log_record["exception"] = self.format_exception(record.exc_info)


def setup_logging(
    service_name: str = "kazana",
    level: str = "INFO",
    environment: str = "development",
) -> None:
    """Configure structured logging for a service."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(KazanaLogFormatter())
    root_logger = logging.getLogger()
    root_logger.addHandler(handler)
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    root_logger = logging.getLogger(service_name)
    root_logger.setLevel(getattr(logging, level.upper(), logging.INFO))


def get_logger(service_name: str = "kazana") -> logging.Logger:
    """Get a structured logger for the given service."""
    return logging.getLogger(service_name)