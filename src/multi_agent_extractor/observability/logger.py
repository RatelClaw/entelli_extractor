"""Structured logging configuration for the multi-agent system."""

import logging
import sys
import json
from datetime import datetime
from typing import Any, Dict, Optional
from contextvars import ContextVar

# Context variables for request-scoped data
request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)
agent_name_var: ContextVar[Optional[str]] = ContextVar("agent_name", default=None)


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }

        # Add request_id if available
        request_id = request_id_var.get()
        if request_id:
            log_data["request_id"] = request_id

        # Add agent_name if available
        agent_name = agent_name_var.get()
        if agent_name:
            log_data["agent_name"] = agent_name

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add any extra fields from the record
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        return json.dumps(log_data)


class StructuredLogger(logging.LoggerAdapter):
    """Logger adapter that adds structured context to log messages."""

    def process(
        self, msg: str, kwargs: Dict[str, Any]
    ) -> tuple[str, Dict[str, Any]]:
        """Process log message and add extra fields."""
        extra = kwargs.get("extra", {})

        # Add context variables to extra fields
        request_id = request_id_var.get()
        if request_id:
            extra["request_id"] = request_id

        agent_name = agent_name_var.get()
        if agent_name:
            extra["agent_name"] = agent_name

        # Store extra fields in a way the formatter can access
        if extra:
            kwargs["extra"] = {"extra_fields": extra}

        return msg, kwargs


def configure_logging(log_level: str = "INFO") -> None:
    """
    Configure structured logging for the application.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    # Create root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Create console handler with structured formatter
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    console_handler.setFormatter(StructuredFormatter())

    root_logger.addHandler(console_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("chromadb").setLevel(logging.WARNING)


def get_logger(name: str) -> StructuredLogger:
    """
    Get a structured logger instance.

    Args:
        name: Logger name (typically __name__)

    Returns:
        StructuredLogger instance
    """
    logger = logging.getLogger(name)
    return StructuredLogger(logger, {})


def set_request_context(request_id: str, agent_name: Optional[str] = None) -> None:
    """
    Set request context for structured logging.

    Args:
        request_id: Unique request identifier
        agent_name: Name of the agent (optional)
    """
    request_id_var.set(request_id)
    if agent_name:
        agent_name_var.set(agent_name)


def clear_request_context() -> None:
    """Clear request context."""
    request_id_var.set(None)
    agent_name_var.set(None)
