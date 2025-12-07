"""OpenTelemetry tracing configuration for distributed agent workflows."""

from typing import Optional, Dict
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.trace import Tracer, Status, StatusCode
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

# Global tracer provider
_tracer_provider: Optional[TracerProvider] = None


def configure_tracing(
    service_name: str = "multi-agent-extractor",
    enable_console_export: bool = False,
) -> None:
    """
    Configure OpenTelemetry tracing for the application.

    Args:
        service_name: Name of the service for tracing
        enable_console_export: Whether to export traces to console (for debugging)
    """
    global _tracer_provider

    # Create resource with service name
    resource = Resource(attributes={SERVICE_NAME: service_name})

    # Create tracer provider
    _tracer_provider = TracerProvider(resource=resource)

    # Add console exporter for debugging if enabled
    if enable_console_export:
        console_exporter = ConsoleSpanExporter()
        console_processor = BatchSpanProcessor(console_exporter)
        _tracer_provider.add_span_processor(console_processor)

    # Set as global tracer provider
    trace.set_tracer_provider(_tracer_provider)


def get_tracer(name: str) -> Tracer:
    """
    Get a tracer instance for creating spans.

    Args:
        name: Tracer name (typically module name)

    Returns:
        Tracer instance
    """
    return trace.get_tracer(name)


def set_span_error(span: trace.Span, error: Exception) -> None:
    """
    Mark a span as failed and record the error.

    Args:
        span: The span to mark as failed
        error: The exception that occurred
    """
    span.set_status(Status(StatusCode.ERROR, str(error)))
    span.record_exception(error)


def get_trace_context() -> Dict[str, str]:
    """
    Get the current trace context for propagation.

    Returns:
        Dictionary containing trace context headers
    """
    propagator = TraceContextTextMapPropagator()
    carrier: Dict[str, str] = {}
    propagator.inject(carrier)
    return carrier


def set_trace_context(carrier: Dict[str, str]) -> None:
    """
    Set trace context from propagated headers.

    Args:
        carrier: Dictionary containing trace context headers
    """
    propagator = TraceContextTextMapPropagator()
    propagator.extract(carrier)
