"""
Monitoring and observability components for Lightning Data Extractor.

This module provides comprehensive monitoring capabilities including:
- OpenTelemetry distributed tracing
- Prometheus metrics collection
- Structured logging with audit trails
- Performance monitoring and alerting
- Custom metrics for LLM usage and costs
"""

from .tracing import TracingManager, get_tracer, trace_async_function, trace_function
from .metrics import MetricsManager, get_metrics_manager, time_async_function, time_function
from .logging import (
    StructuredLogger, LoggerManager, AuditEvent, AuditEventType,
    get_logger, set_request_context, clear_request_context
)
from .performance import PerformanceMonitor, PerformanceThreshold, Severity
from .alerts import AlertManager, Alert, AlertChannel
from .setup import MonitoringSystem, initialize_monitoring_system, get_monitoring_system
# Optional middleware imports
try:
    from .middleware import (
        add_metrics_middleware, add_logging_middleware, add_performance_middleware,
        add_all_monitoring_middleware
    )
    MIDDLEWARE_AVAILABLE = True
except ImportError:
    MIDDLEWARE_AVAILABLE = False
    # Create dummy functions
    def add_metrics_middleware(*args, **kwargs): pass
    def add_logging_middleware(*args, **kwargs): pass
    def add_performance_middleware(*args, **kwargs): pass
    def add_all_monitoring_middleware(*args, **kwargs): pass

__all__ = [
    # Core managers
    "TracingManager",
    "MetricsManager", 
    "StructuredLogger",
    "LoggerManager",
    "PerformanceMonitor",
    "AlertManager",
    "MonitoringSystem",
    
    # Factory functions
    "get_tracer",
    "get_metrics_manager",
    "get_logger",
    "initialize_monitoring_system",
    "get_monitoring_system",
    
    # Decorators
    "trace_async_function",
    "trace_function",
    "time_async_function", 
    "time_function",
    
    # Context management
    "set_request_context",
    "clear_request_context",
    
    # Data models
    "AuditEvent",
    "AuditEventType",
    "PerformanceThreshold",
    "Severity",
    "Alert",
    "AlertChannel",
    
    # Middleware
    "add_metrics_middleware",
    "add_logging_middleware", 
    "add_performance_middleware",
    "add_all_monitoring_middleware",
]