"""
Structured logging system with request correlation and audit trails.

Provides comprehensive logging with structured data, request correlation,
and audit logging for all data access and extraction operations.
"""

import json
import logging
import sys
import time
from typing import Any, Dict, Optional, List, Union
from contextvars import ContextVar
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timezone

import structlog
from structlog.stdlib import LoggerFactory


class LogLevel(str, Enum):
    """Log levels for structured logging."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AuditEventType(str, Enum):
    """Types of audit events."""
    DATA_ACCESS = "data_access"
    EXTRACTION_START = "extraction_start"
    EXTRACTION_COMPLETE = "extraction_complete"
    EXTRACTION_ERROR = "extraction_error"
    SCHEMA_ANALYSIS = "schema_analysis"
    QUERY_EXECUTION = "query_execution"
    LLM_REQUEST = "llm_request"
    CACHE_ACCESS = "cache_access"
    AUTHENTICATION = "authentication"
    AUTHORIZATION = "authorization"
    CONFIGURATION_CHANGE = "configuration_change"
    SYSTEM_EVENT = "system_event"


@dataclass
class LogContext:
    """Context information for structured logging."""
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    component_name: Optional[str] = None
    operation_name: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    timestamp: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary, excluding None values."""
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class AuditEvent:
    """Audit event for compliance and security logging."""
    event_type: AuditEventType
    event_id: str
    timestamp: str
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    component: Optional[str] = None
    action: Optional[str] = None
    resource: Optional[str] = None
    result: Optional[str] = None  # success, failure, partial
    details: Dict[str, Any] = field(default_factory=dict)
    sensitive_data_accessed: bool = False
    data_sources: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for logging."""
        return asdict(self)


# Context variables for request correlation
_request_context: ContextVar[LogContext] = ContextVar('request_context', default=LogContext())


class StructuredLogger:
    """Structured logger with context management and audit capabilities."""
    
    def __init__(
        self,
        name: str,
        level: LogLevel = LogLevel.INFO,
        enable_audit: bool = True,
        audit_file: Optional[str] = None
    ):
        self.name = name
        self.level = level
        self.enable_audit = enable_audit
        self.audit_file = audit_file
        
        # Configure structlog
        self._configure_structlog()
        
        # Get logger instance
        self.logger = structlog.get_logger(name)
        
        # Setup audit logger if enabled
        if self.enable_audit:
            self._setup_audit_logger()
    
    def _configure_structlog(self) -> None:
        """Configure structlog with processors and formatters."""
        
        # Configure processors
        processors = [
            # Add timestamp
            structlog.processors.TimeStamper(fmt="ISO"),
            
            # Add log level
            structlog.stdlib.add_log_level,
            
            # Add logger name
            structlog.stdlib.add_logger_name,
            
            # Add context from contextvars
            self._add_context_processor,
            
            # Add performance data
            self._add_performance_processor,
            
            # Stack info for errors
            structlog.processors.StackInfoRenderer(),
            
            # Exception formatting
            structlog.dev.set_exc_info,
            
            # JSON formatting for production
            structlog.processors.JSONRenderer() if self._is_production() else structlog.dev.ConsoleRenderer()
        ]
        
        # Configure structlog
        structlog.configure(
            processors=processors,
            wrapper_class=structlog.stdlib.BoundLogger,
            logger_factory=LoggerFactory(),
            cache_logger_on_first_use=True,
        )
        
        # Configure standard library logging
        logging.basicConfig(
            format="%(message)s",
            stream=sys.stdout,
            level=getattr(logging, self.level.value.upper())
        )
    
    def _setup_audit_logger(self) -> None:
        """Setup separate audit logger."""
        
        audit_logger = logging.getLogger(f"{self.name}.audit")
        audit_logger.setLevel(logging.INFO)
        
        # Create audit file handler if specified
        if self.audit_file:
            handler = logging.FileHandler(self.audit_file)
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            audit_logger.addHandler(handler)
        
        self.audit_logger = audit_logger
    
    def _is_production(self) -> bool:
        """Check if running in production environment."""
        import os
        return os.getenv('ENVIRONMENT', 'development') == 'production'
    
    def _add_context_processor(self, logger, method_name, event_dict):
        """Add context information to log entries."""
        
        context = _request_context.get()
        if context:
            event_dict.update(context.to_dict())
        
        return event_dict
    
    def _add_performance_processor(self, logger, method_name, event_dict):
        """Add performance metrics to log entries."""
        
        # Add memory usage if available
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            
            event_dict.update({
                'memory_rss_mb': round(memory_info.rss / 1024 / 1024, 2),
                'memory_vms_mb': round(memory_info.vms / 1024 / 1024, 2),
                'cpu_percent': process.cpu_percent()
            })
        except Exception:
            pass  # Don't fail logging if performance data unavailable
        
        return event_dict
    
    def set_context(self, **kwargs) -> None:
        """Set logging context for current request."""
        
        current_context = _request_context.get()
        
        # Update context with new values
        updated_context = LogContext(
            request_id=kwargs.get('request_id', current_context.request_id),
            user_id=kwargs.get('user_id', current_context.user_id),
            session_id=kwargs.get('session_id', current_context.session_id),
            component_name=kwargs.get('component_name', current_context.component_name),
            operation_name=kwargs.get('operation_name', current_context.operation_name),
            trace_id=kwargs.get('trace_id', current_context.trace_id),
            span_id=kwargs.get('span_id', current_context.span_id),
            timestamp=kwargs.get('timestamp', current_context.timestamp)
        )
        
        _request_context.set(updated_context)
    
    def clear_context(self) -> None:
        """Clear logging context."""
        _request_context.set(LogContext())
    
    def debug(self, message: str, **kwargs) -> None:
        """Log debug message."""
        self.logger.debug(message, **kwargs)
    
    def info(self, message: str, **kwargs) -> None:
        """Log info message."""
        self.logger.info(message, **kwargs)
    
    def warning(self, message: str, **kwargs) -> None:
        """Log warning message."""
        self.logger.warning(message, **kwargs)
    
    def error(self, message: str, **kwargs) -> None:
        """Log error message."""
        self.logger.error(message, **kwargs)
    
    def critical(self, message: str, **kwargs) -> None:
        """Log critical message."""
        self.logger.critical(message, **kwargs)
    
    def exception(self, message: str, **kwargs) -> None:
        """Log exception with traceback."""
        self.logger.exception(message, **kwargs)
    
    def audit(self, event: AuditEvent) -> None:
        """Log audit event."""
        
        if not self.enable_audit:
            return
        
        # Log to main logger
        self.info(
            "Audit event",
            event_type=event.event_type.value,
            event_id=event.event_id,
            audit_event=event.to_dict()
        )
        
        # Log to audit logger if available
        if hasattr(self, 'audit_logger'):
            self.audit_logger.info(json.dumps(event.to_dict()))
    
    def log_extraction_start(
        self,
        request_id: str,
        intent: str,
        sector: str,
        data_sources: List[str],
        user_id: Optional[str] = None
    ) -> None:
        """Log extraction process start."""
        
        event = AuditEvent(
            event_type=AuditEventType.EXTRACTION_START,
            event_id=f"extraction_start_{request_id}_{int(time.time())}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id,
            user_id=user_id,
            component="extraction_orchestrator",
            action="start_extraction",
            result="started",
            details={
                "intent": intent,
                "sector": sector,
                "data_source_count": len(data_sources)
            },
            data_sources=data_sources
        )
        
        self.audit(event)
    
    def log_extraction_complete(
        self,
        request_id: str,
        duration_seconds: float,
        fields_extracted: int,
        quality_score: Optional[float] = None,
        user_id: Optional[str] = None
    ) -> None:
        """Log extraction process completion."""
        
        event = AuditEvent(
            event_type=AuditEventType.EXTRACTION_COMPLETE,
            event_id=f"extraction_complete_{request_id}_{int(time.time())}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id,
            user_id=user_id,
            component="extraction_orchestrator",
            action="complete_extraction",
            result="success",
            details={
                "duration_seconds": duration_seconds,
                "fields_extracted": fields_extracted,
                "quality_score": quality_score
            }
        )
        
        self.audit(event)
    
    def log_data_access(
        self,
        resource: str,
        action: str,
        user_id: Optional[str] = None,
        request_id: Optional[str] = None,
        sensitive_data: bool = False,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log data access for compliance."""
        
        event = AuditEvent(
            event_type=AuditEventType.DATA_ACCESS,
            event_id=f"data_access_{int(time.time())}_{hash(resource) % 10000}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id,
            user_id=user_id,
            component="data_access",
            action=action,
            resource=resource,
            result="accessed",
            details=details or {},
            sensitive_data_accessed=sensitive_data
        )
        
        self.audit(event)
    
    def log_llm_request(
        self,
        provider: str,
        model: str,
        operation_type: str,
        input_tokens: int,
        output_tokens: int,
        cost: float,
        duration_seconds: float,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> None:
        """Log LLM API request for cost tracking."""
        
        event = AuditEvent(
            event_type=AuditEventType.LLM_REQUEST,
            event_id=f"llm_request_{request_id}_{int(time.time())}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id,
            user_id=user_id,
            component="llm_provider",
            action=operation_type,
            resource=f"{provider}/{model}",
            result="success",
            details={
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost_usd": cost,
                "duration_seconds": duration_seconds
            }
        )
        
        self.audit(event)
    
    def log_query_execution(
        self,
        query_type: str,
        table_names: List[str],
        duration_seconds: float,
        rows_returned: int,
        request_id: Optional[str] = None,
        user_id: Optional[str] = None
    ) -> None:
        """Log database query execution."""
        
        event = AuditEvent(
            event_type=AuditEventType.QUERY_EXECUTION,
            event_id=f"query_execution_{request_id}_{int(time.time())}",
            timestamp=datetime.now(timezone.utc).isoformat(),
            request_id=request_id,
            user_id=user_id,
            component="query_executor",
            action="execute_query",
            resource=",".join(table_names),
            result="success",
            details={
                "query_type": query_type,
                "duration_seconds": duration_seconds,
                "rows_returned": rows_returned
            },
            data_sources=table_names
        )
        
        self.audit(event)


class LoggerManager:
    """Manages structured loggers across the application."""
    
    def __init__(self):
        self.loggers: Dict[str, StructuredLogger] = {}
        self.default_level = LogLevel.INFO
        self.audit_enabled = True
        self.audit_file: Optional[str] = None
    
    def configure(
        self,
        default_level: LogLevel = LogLevel.INFO,
        audit_enabled: bool = True,
        audit_file: Optional[str] = None
    ) -> None:
        """Configure logger manager settings."""
        
        self.default_level = default_level
        self.audit_enabled = audit_enabled
        self.audit_file = audit_file
    
    def get_logger(
        self,
        name: str,
        level: Optional[LogLevel] = None,
        enable_audit: Optional[bool] = None
    ) -> StructuredLogger:
        """Get or create structured logger."""
        
        if name not in self.loggers:
            self.loggers[name] = StructuredLogger(
                name=name,
                level=level or self.default_level,
                enable_audit=enable_audit if enable_audit is not None else self.audit_enabled,
                audit_file=self.audit_file
            )
        
        return self.loggers[name]
    
    def set_global_context(self, **kwargs) -> None:
        """Set context for all loggers."""
        
        for logger in self.loggers.values():
            logger.set_context(**kwargs)
    
    def clear_global_context(self) -> None:
        """Clear context for all loggers."""
        
        for logger in self.loggers.values():
            logger.clear_context()


# Global logger manager instance
_logger_manager: Optional[LoggerManager] = None


def initialize_logging(
    default_level: LogLevel = LogLevel.INFO,
    audit_enabled: bool = True,
    audit_file: Optional[str] = None
) -> LoggerManager:
    """Initialize global logging system."""
    
    global _logger_manager
    
    _logger_manager = LoggerManager()
    _logger_manager.configure(
        default_level=default_level,
        audit_enabled=audit_enabled,
        audit_file=audit_file
    )
    
    return _logger_manager


def get_logger_manager() -> LoggerManager:
    """Get the global logger manager instance."""
    
    global _logger_manager
    
    if not _logger_manager:
        # Auto-initialize with defaults
        _logger_manager = LoggerManager()
        _logger_manager.configure()
    
    return _logger_manager


def get_logger(name: str) -> StructuredLogger:
    """Get structured logger by name."""
    
    return get_logger_manager().get_logger(name)


def set_request_context(**kwargs) -> None:
    """Set request context for current execution."""
    
    context = LogContext(**kwargs)
    _request_context.set(context)


def clear_request_context() -> None:
    """Clear request context."""
    
    _request_context.set(LogContext())


def get_request_context() -> LogContext:
    """Get current request context."""
    
    return _request_context.get()