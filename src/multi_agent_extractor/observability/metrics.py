"""Prometheus metrics for monitoring agent performance and system health."""

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest
from typing import Optional

# Global registry for metrics
_registry: Optional[CollectorRegistry] = None

# Request metrics
request_counter: Optional[Counter] = None
request_duration: Optional[Histogram] = None

# Agent metrics
agent_execution_time: Optional[Histogram] = None
agent_success_counter: Optional[Counter] = None
agent_failure_counter: Optional[Counter] = None

# Error metrics
error_counter: Optional[Counter] = None

# System metrics
active_requests: Optional[Gauge] = None


def configure_metrics(registry: Optional[CollectorRegistry] = None) -> None:
    """
    Configure Prometheus metrics for the application.

    Args:
        registry: Optional custom registry (uses default if not provided)
    """
    global _registry
    global request_counter, request_duration
    global agent_execution_time, agent_success_counter, agent_failure_counter
    global error_counter, active_requests

    _registry = registry or CollectorRegistry()

    # Request metrics
    request_counter = Counter(
        "extraction_requests_total",
        "Total number of extraction requests",
        ["status"],
        registry=_registry,
    )

    request_duration = Histogram(
        "extraction_duration_seconds",
        "Request processing duration in seconds",
        ["status"],
        buckets=(1, 5, 10, 30, 60, 120, 300),
        registry=_registry,
    )

    # Agent metrics
    agent_execution_time = Histogram(
        "agent_execution_seconds",
        "Agent execution time in seconds",
        ["agent_name", "status"],
        buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60),
        registry=_registry,
    )

    agent_success_counter = Counter(
        "agent_executions_success_total",
        "Total number of successful agent executions",
        ["agent_name"],
        registry=_registry,
    )

    agent_failure_counter = Counter(
        "agent_executions_failure_total",
        "Total number of failed agent executions",
        ["agent_name"],
        registry=_registry,
    )

    # Error metrics
    error_counter = Counter(
        "errors_total",
        "Total number of errors",
        ["error_type", "agent_name"],
        registry=_registry,
    )

    # System metrics
    active_requests = Gauge(
        "active_requests",
        "Number of currently active requests",
        registry=_registry,
    )


def get_metrics() -> bytes:
    """
    Get current metrics in Prometheus format.

    Returns:
        Metrics data in Prometheus text format
    """
    if _registry is None:
        configure_metrics()
    return generate_latest(_registry)


def increment_request_counter(status: str) -> None:
    """
    Increment the request counter.

    Args:
        status: Request status (success, partial, error)
    """
    if request_counter:
        request_counter.labels(status=status).inc()


def observe_request_duration(duration: float, status: str) -> None:
    """
    Record request duration.

    Args:
        duration: Duration in seconds
        status: Request status (success, partial, error)
    """
    if request_duration:
        request_duration.labels(status=status).observe(duration)


def observe_agent_execution(agent_name: str, duration: float, status: str) -> None:
    """
    Record agent execution time.

    Args:
        agent_name: Name of the agent
        duration: Execution duration in seconds
        status: Execution status (success, failure)
    """
    if agent_execution_time:
        agent_execution_time.labels(agent_name=agent_name, status=status).observe(duration)


def increment_agent_success(agent_name: str) -> None:
    """
    Increment agent success counter.

    Args:
        agent_name: Name of the agent
    """
    if agent_success_counter:
        agent_success_counter.labels(agent_name=agent_name).inc()


def increment_agent_failure(agent_name: str) -> None:
    """
    Increment agent failure counter.

    Args:
        agent_name: Name of the agent
    """
    if agent_failure_counter:
        agent_failure_counter.labels(agent_name=agent_name).inc()


def increment_error_counter(error_type: str, agent_name: str = "unknown") -> None:
    """
    Increment error counter.

    Args:
        error_type: Type of error
        agent_name: Name of the agent where error occurred
    """
    if error_counter:
        error_counter.labels(error_type=error_type, agent_name=agent_name).inc()


def increment_active_requests() -> None:
    """Increment active requests gauge."""
    if active_requests:
        active_requests.inc()


def decrement_active_requests() -> None:
    """Decrement active requests gauge."""
    if active_requests:
        active_requests.dec()
