"""Observability module for logging, tracing, and metrics."""

from .logger import (
    get_logger,
    configure_logging,
    set_request_context,
    clear_request_context,
)
from .tracer import get_tracer, configure_tracing, set_span_error
from .metrics import (
    request_counter,
    request_duration,
    agent_execution_time,
    error_counter,
    configure_metrics,
    get_metrics,
    increment_request_counter,
    observe_request_duration,
    observe_agent_execution,
    increment_agent_success,
    increment_agent_failure,
    increment_error_counter,
    increment_active_requests,
    decrement_active_requests,
)
from .observable_agent import ObservableAgent

__all__ = [
    # Logger
    "get_logger",
    "configure_logging",
    "set_request_context",
    "clear_request_context",
    # Tracer
    "get_tracer",
    "configure_tracing",
    "set_span_error",
    # Metrics
    "request_counter",
    "request_duration",
    "agent_execution_time",
    "error_counter",
    "configure_metrics",
    "get_metrics",
    "increment_request_counter",
    "observe_request_duration",
    "observe_agent_execution",
    "increment_agent_success",
    "increment_agent_failure",
    "increment_error_counter",
    "increment_active_requests",
    "decrement_active_requests",
    # Observable Agent
    "ObservableAgent",
]
