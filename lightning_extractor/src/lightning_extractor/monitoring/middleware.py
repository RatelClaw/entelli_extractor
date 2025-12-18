"""
FastAPI middleware for monitoring integration.

Provides middleware for automatic request tracking, metrics collection,
and structured logging for all API requests.
"""

import time
import uuid
from typing import Callable, Optional

# Optional FastAPI imports
try:
    from fastapi import FastAPI, Request, Response
    from fastapi.middleware.base import BaseHTTPMiddleware
    from starlette.middleware.base import RequestResponseEndpoint
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    # Create dummy classes for type hints
    class FastAPI: pass
    class Request: pass
    class Response: pass
    class BaseHTTPMiddleware: pass
    class RequestResponseEndpoint: pass

from .metrics import MetricsManager
from .logging import LoggerManager, set_request_context, clear_request_context


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for automatic metrics collection."""
    
    def __init__(self, app: FastAPI, metrics_manager: MetricsManager):
        super().__init__(app)
        self.metrics_manager = metrics_manager
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Process request and collect metrics."""
        
        start_time = time.time()
        
        # Extract request information
        method = request.method
        path = request.url.path
        
        # Process request
        try:
            response = await call_next(request)
            status_code = response.status_code
            
        except Exception as e:
            # Record error metrics
            self.metrics_manager.record_error(
                component="api",
                error_type=type(e).__name__,
                severity="error"
            )
            raise
        
        finally:
            # Calculate duration
            duration = time.time() - start_time
            
            # Record request metrics
            self.metrics_manager.record_request(
                method=method,
                endpoint=path,
                status_code=status_code if 'response' in locals() else 500,
                duration=duration
            )
        
        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for automatic request logging and context management."""
    
    def __init__(self, app: FastAPI, logger_manager: LoggerManager):
        super().__init__(app)
        self.logger_manager = logger_manager
        self.logger = logger_manager.get_logger("api.requests")
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Process request with structured logging."""
        
        start_time = time.time()
        
        # Generate request ID if not present
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # Extract user information if available
        user_id = request.headers.get("X-User-ID")
        session_id = request.headers.get("X-Session-ID")
        
        # Set request context
        set_request_context(
            request_id=request_id,
            user_id=user_id,
            session_id=session_id,
            component_name="api",
            operation_name=f"{request.method} {request.url.path}"
        )
        
        # Log request start
        self.logger.info(
            "Request started",
            method=request.method,
            path=request.url.path,
            query_params=dict(request.query_params),
            user_agent=request.headers.get("User-Agent"),
            client_ip=self._get_client_ip(request)
        )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Log successful request
            self.logger.info(
                "Request completed",
                status_code=response.status_code,
                duration_seconds=duration,
                response_size=response.headers.get("Content-Length")
            )
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            return response
            
        except Exception as e:
            # Calculate duration
            duration = time.time() - start_time
            
            # Log error
            self.logger.error(
                "Request failed",
                error_type=type(e).__name__,
                error_message=str(e),
                duration_seconds=duration
            )
            
            raise
            
        finally:
            # Clear request context
            clear_request_context()
    
    def _get_client_ip(self, request: Request) -> Optional[str]:
        """Extract client IP address from request."""
        
        # Check for forwarded headers first
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # Fallback to client host
        if request.client:
            return request.client.host
        
        return None


class PerformanceMiddleware(BaseHTTPMiddleware):
    """Middleware for performance monitoring and threshold checking."""
    
    def __init__(self, app: FastAPI, metrics_manager: MetricsManager):
        super().__init__(app)
        self.metrics_manager = metrics_manager
        self.logger = None  # Will be set when logger manager is available
    
    def set_logger(self, logger_manager: LoggerManager) -> None:
        """Set logger for performance monitoring."""
        self.logger = logger_manager.get_logger("api.performance")
    
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Monitor request performance."""
        
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Check for performance threshold violations
            self._check_performance_thresholds(request, response, duration)
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            
            # Log performance data even for failed requests
            if self.logger:
                self.logger.warning(
                    "Request failed with performance data",
                    method=request.method,
                    path=request.url.path,
                    duration_seconds=duration,
                    error_type=type(e).__name__
                )
            
            raise
    
    def _check_performance_thresholds(
        self,
        request: Request,
        response: Response,
        duration: float
    ) -> None:
        """Check if request violates performance thresholds."""
        
        # Check latency thresholds
        if duration > 10.0:  # 10 second threshold
            self.metrics_manager.record_performance_violation(
                metric_name="request_latency",
                threshold_type="latency"
            )
            
            if self.logger:
                self.logger.warning(
                    "Request latency threshold exceeded",
                    method=request.method,
                    path=request.url.path,
                    duration_seconds=duration,
                    threshold_seconds=10.0
                )
        
        # Check for error responses
        if response.status_code >= 500:
            self.metrics_manager.record_error(
                component="api",
                error_type="server_error",
                severity="error"
            )


def add_metrics_middleware(app: FastAPI, metrics_manager: MetricsManager) -> None:
    """Add metrics collection middleware to FastAPI app."""
    if FASTAPI_AVAILABLE:
        app.add_middleware(MetricsMiddleware, metrics_manager=metrics_manager)


def add_logging_middleware(app: FastAPI, logger_manager: LoggerManager) -> None:
    """Add structured logging middleware to FastAPI app."""
    if FASTAPI_AVAILABLE:
        app.add_middleware(LoggingMiddleware, logger_manager=logger_manager)


def add_performance_middleware(
    app: FastAPI,
    metrics_manager: MetricsManager,
    logger_manager: Optional[LoggerManager] = None
) -> None:
    """Add performance monitoring middleware to FastAPI app."""
    
    if not FASTAPI_AVAILABLE:
        return
    
    middleware = PerformanceMiddleware(app, metrics_manager)
    
    if logger_manager:
        middleware.set_logger(logger_manager)
    
    app.add_middleware(PerformanceMiddleware, metrics_manager=metrics_manager)


def add_all_monitoring_middleware(
    app: FastAPI,
    metrics_manager: MetricsManager,
    logger_manager: LoggerManager
) -> None:
    """Add all monitoring middleware to FastAPI app."""
    
    if not FASTAPI_AVAILABLE:
        return
    
    # Add in reverse order (last added is executed first)
    add_performance_middleware(app, metrics_manager, logger_manager)
    add_metrics_middleware(app, metrics_manager)
    add_logging_middleware(app, logger_manager)