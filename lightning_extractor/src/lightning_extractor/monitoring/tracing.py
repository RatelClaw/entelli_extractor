"""
OpenTelemetry distributed tracing implementation.

Provides comprehensive tracing across all system components with
automatic instrumentation and custom span creation.
"""

import os
import time
from typing import Any, Dict, Optional, Callable
from contextlib import contextmanager
from functools import wraps

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
# Optional imports for instrumentation
try:
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
except ImportError:
    FastAPIInstrumentor = None

try:
    from opentelemetry.instrumentation.requests import RequestsInstrumentor
except ImportError:
    RequestsInstrumentor = None

try:
    from opentelemetry.instrumentation.redis import RedisInstrumentor
except ImportError:
    RedisInstrumentor = None

try:
    from opentelemetry.exporter.jaeger.thrift import JaegerExporter
except ImportError:
    JaegerExporter = None

try:
    from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
except ImportError:
    OTLPSpanExporter = None


class TracingManager:
    """Manages OpenTelemetry tracing configuration and instrumentation."""
    
    def __init__(
        self,
        service_name: str = "lightning-data-extractor",
        service_version: str = "0.1.0",
        environment: str = "development",
        jaeger_endpoint: Optional[str] = None,
        otlp_endpoint: Optional[str] = None,
    ):
        self.service_name = service_name
        self.service_version = service_version
        self.environment = environment
        self.jaeger_endpoint = jaeger_endpoint
        self.otlp_endpoint = otlp_endpoint
        self._tracer_provider: Optional[TracerProvider] = None
        self._tracer: Optional[trace.Tracer] = None
        
    def initialize(self) -> None:
        """Initialize OpenTelemetry tracing with configured exporters."""
        
        # Create resource with service information
        resource = Resource.create({
            "service.name": self.service_name,
            "service.version": self.service_version,
            "deployment.environment": self.environment,
        })
        
        # Create tracer provider
        self._tracer_provider = TracerProvider(resource=resource)
        trace.set_tracer_provider(self._tracer_provider)
        
        # Configure exporters
        self._configure_exporters()
        
        # Auto-instrument common libraries
        self._setup_auto_instrumentation()
        
        # Get tracer instance
        self._tracer = trace.get_tracer(
            instrumenting_module_name=__name__,
            instrumenting_library_version=self.service_version,
        )
        
    def _configure_exporters(self) -> None:
        """Configure span exporters based on environment and settings."""
        
        if not self._tracer_provider:
            return
            
        # Always add console exporter for development
        if self.environment == "development":
            console_exporter = ConsoleSpanExporter()
            console_processor = BatchSpanProcessor(console_exporter)
            self._tracer_provider.add_span_processor(console_processor)
        
        # Add Jaeger exporter if configured and available
        if self.jaeger_endpoint and JaegerExporter:
            try:
                jaeger_exporter = JaegerExporter(
                    agent_host_name=self.jaeger_endpoint.split(":")[0],
                    agent_port=int(self.jaeger_endpoint.split(":")[1]) if ":" in self.jaeger_endpoint else 14268,
                )
                jaeger_processor = BatchSpanProcessor(jaeger_exporter)
                self._tracer_provider.add_span_processor(jaeger_processor)
            except Exception:
                pass  # Jaeger export is optional
            
        # Add OTLP exporter if configured and available
        if self.otlp_endpoint and OTLPSpanExporter:
            try:
                otlp_exporter = OTLPSpanExporter(endpoint=self.otlp_endpoint)
                otlp_processor = BatchSpanProcessor(otlp_exporter)
                self._tracer_provider.add_span_processor(otlp_processor)
            except Exception:
                pass  # OTLP export is optional
    
    def _setup_auto_instrumentation(self) -> None:
        """Setup automatic instrumentation for common libraries."""
        
        # Instrument HTTP requests (if available)
        if RequestsInstrumentor:
            try:
                RequestsInstrumentor().instrument()
            except Exception:
                pass  # Requests instrumentation is optional
        
        # Instrument Redis (if available)
        if RedisInstrumentor:
            try:
                RedisInstrumentor().instrument()
            except Exception:
                pass  # Redis instrumentation is optional
    
    def instrument_fastapi(self, app) -> None:
        """Instrument FastAPI application for automatic tracing."""
        if FastAPIInstrumentor:
            try:
                FastAPIInstrumentor.instrument_app(app)
            except Exception:
                pass  # FastAPI instrumentation is optional
    
    def get_tracer(self) -> trace.Tracer:
        """Get the configured tracer instance."""
        if not self._tracer:
            raise RuntimeError("TracingManager not initialized. Call initialize() first.")
        return self._tracer
    
    @contextmanager
    def trace_operation(
        self,
        operation_name: str,
        attributes: Optional[Dict[str, Any]] = None,
        record_exception: bool = True,
    ):
        """Context manager for tracing operations with automatic error handling."""
        
        tracer = self.get_tracer()
        
        with tracer.start_as_current_span(operation_name) as span:
            # Add attributes if provided
            if attributes:
                for key, value in attributes.items():
                    span.set_attribute(key, str(value))
            
            start_time = time.time()
            
            try:
                yield span
                
                # Record success
                span.set_status(trace.Status(trace.StatusCode.OK))
                
            except Exception as e:
                # Record exception details
                if record_exception:
                    span.record_exception(e)
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR,
                            description=str(e)
                        )
                    )
                raise
                
            finally:
                # Record execution time
                execution_time = time.time() - start_time
                span.set_attribute("execution_time_seconds", execution_time)


def trace_async_function(
    operation_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
):
    """Decorator for tracing async functions."""
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = get_tracer()
            span_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            with tracer.start_as_current_span(span_name) as span:
                # Add function attributes
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, str(value))
                
                start_time = time.time()
                
                try:
                    result = await func(*args, **kwargs)
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    return result
                    
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR,
                            description=str(e)
                        )
                    )
                    raise
                    
                finally:
                    execution_time = time.time() - start_time
                    span.set_attribute("execution_time_seconds", execution_time)
        
        return wrapper
    return decorator


def trace_function(
    operation_name: Optional[str] = None,
    attributes: Optional[Dict[str, Any]] = None,
):
    """Decorator for tracing synchronous functions."""
    
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            tracer = get_tracer()
            span_name = operation_name or f"{func.__module__}.{func.__name__}"
            
            with tracer.start_as_current_span(span_name) as span:
                # Add function attributes
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)
                
                # Add custom attributes
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, str(value))
                
                start_time = time.time()
                
                try:
                    result = func(*args, **kwargs)
                    span.set_status(trace.Status(trace.StatusCode.OK))
                    return result
                    
                except Exception as e:
                    span.record_exception(e)
                    span.set_status(
                        trace.Status(
                            trace.StatusCode.ERROR,
                            description=str(e)
                        )
                    )
                    raise
                    
                finally:
                    execution_time = time.time() - start_time
                    span.set_attribute("execution_time_seconds", execution_time)
        
        return wrapper
    return decorator


# Global tracing manager instance
_tracing_manager: Optional[TracingManager] = None


def initialize_tracing(
    service_name: str = "lightning-data-extractor",
    service_version: str = "0.1.0",
    environment: str = "development",
    jaeger_endpoint: Optional[str] = None,
    otlp_endpoint: Optional[str] = None,
) -> TracingManager:
    """Initialize global tracing manager."""
    
    global _tracing_manager
    
    _tracing_manager = TracingManager(
        service_name=service_name,
        service_version=service_version,
        environment=environment,
        jaeger_endpoint=jaeger_endpoint,
        otlp_endpoint=otlp_endpoint,
    )
    
    _tracing_manager.initialize()
    return _tracing_manager


def get_tracing_manager() -> TracingManager:
    """Get the global tracing manager instance."""
    if not _tracing_manager:
        raise RuntimeError("Tracing not initialized. Call initialize_tracing() first.")
    return _tracing_manager


def get_tracer() -> trace.Tracer:
    """Get the global tracer instance."""
    global _tracing_manager
    if not _tracing_manager:
        # Auto-initialize with defaults
        _tracing_manager = TracingManager()
        _tracing_manager.initialize()
    return _tracing_manager.get_tracer()