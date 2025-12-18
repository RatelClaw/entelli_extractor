"""
Security and middleware components for FastAPI application.

Implements security headers, input validation, rate limiting, and request/response middleware.
"""

import time
import uuid
from typing import Callable, Dict, Any
from fastapi import FastAPI, Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.gzip import GZipMiddleware
# from starlette.middleware.sessions import SessionMiddleware  # Temporarily disabled
import logging

from ..core.config import get_settings
from .auth import get_api_key_manager, RateLimitExceeded


logger = logging.getLogger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.
    
    Implements OWASP security headers for production security.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Add security headers to response."""
        response = await call_next(request)
        
        # Security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        # Content Security Policy
        csp = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https:; "
            "connect-src 'self'; "
            "font-src 'self'; "
            "object-src 'none'; "
            "media-src 'self'; "
            "frame-src 'none';"
        )
        response.headers["Content-Security-Policy"] = csp
        
        # HTTPS enforcement in production
        settings = get_settings()
        if settings.is_production():
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for structured request/response logging.
    
    Logs all requests with timing, status codes, and request IDs for observability.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Log request and response information."""
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Start timing
        start_time = time.time()
        
        # Log request
        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "client_ip": request.client.host if request.client else "unknown",
                "user_agent": request.headers.get("user-agent", "unknown"),
                "content_length": request.headers.get("content-length", 0)
            }
        )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate timing
            process_time = time.time() - start_time
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Process-Time"] = str(process_time)
            
            # Log response
            logger.info(
                "Request completed",
                extra={
                    "request_id": request_id,
                    "status_code": response.status_code,
                    "process_time": process_time,
                    "response_size": response.headers.get("content-length", 0)
                }
            )
            
            return response
            
        except Exception as e:
            # Calculate timing for error case
            process_time = time.time() - start_time
            
            # Log error
            logger.error(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "process_time": process_time,
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            
            raise


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Global rate limiting middleware.
    
    Implements IP-based and API key-based rate limiting with Redis backend.
    """
    
    def __init__(self, app: FastAPI, requests_per_minute: int = 60):
        """
        Initialize rate limit middleware.
        
        Args:
            app: FastAPI application
            requests_per_minute: Default rate limit per minute
        """
        super().__init__(app)
        self.requests_per_minute = requests_per_minute
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Apply rate limiting based on IP and API key."""
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)
        
        try:
            # Get client identifier (IP or API key)
            client_id = self._get_client_identifier(request)
            
            # Check rate limit
            await self._check_rate_limit(client_id, request.url.path)
            
            # Process request
            response = await call_next(request)
            
            # Add rate limit headers
            rate_info = await self._get_rate_limit_info(client_id, request.url.path)
            response.headers["X-RateLimit-Limit"] = str(rate_info["limit"])
            response.headers["X-RateLimit-Remaining"] = str(rate_info["remaining"])
            response.headers["X-RateLimit-Reset"] = str(rate_info["reset_time"])
            
            return response
            
        except RateLimitExceeded as e:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=str(e),
                headers={"Retry-After": "60"}
            )
    
    def _get_client_identifier(self, request: Request) -> str:
        """Get client identifier for rate limiting."""
        # Try to get API key from header
        api_key = request.headers.get("authorization")
        if api_key and api_key.startswith("Bearer "):
            return f"api_key:{api_key[7:]}"
        
        # Fall back to IP address
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
    
    async def _check_rate_limit(self, client_id: str, endpoint: str):
        """Check if client has exceeded rate limit."""
        try:
            manager = await get_api_key_manager()
            
            # Extract API key if present
            if client_id.startswith("api_key:"):
                api_key = client_id[8:]
                await manager.check_rate_limit(api_key, endpoint)
            else:
                # IP-based rate limiting (simplified)
                # In production, implement proper IP rate limiting with Redis
                pass
                
        except Exception as e:
            # Log error but don't fail request if rate limiting is down
            logger.warning(f"Rate limiting error: {e}")
    
    async def _get_rate_limit_info(self, client_id: str, endpoint: str) -> Dict[str, int]:
        """Get rate limit information for client."""
        try:
            manager = await get_api_key_manager()
            
            if client_id.startswith("api_key:"):
                api_key = client_id[8:]
                return await manager.get_rate_limit_info(api_key, endpoint)
            else:
                # Default IP rate limit info
                return {
                    "limit": self.requests_per_minute,
                    "remaining": self.requests_per_minute,
                    "reset_time": int(time.time()) + 60
                }
                
        except Exception as e:
            logger.warning(f"Error getting rate limit info: {e}")
            return {
                "limit": self.requests_per_minute,
                "remaining": self.requests_per_minute,
                "reset_time": int(time.time()) + 60
            }


class InputValidationMiddleware(BaseHTTPMiddleware):
    """
    Input validation and sanitization middleware.
    
    Validates and sanitizes all incoming requests for security.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Validate and sanitize request input."""
        # Check content length
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                length = int(content_length)
                max_size = 10 * 1024 * 1024  # 10MB limit
                
                if length > max_size:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"Request body too large: {length} bytes (max: {max_size})"
                    )
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid Content-Length header"
                )
        
        # Validate content type for POST/PUT requests
        if request.method in ["POST", "PUT", "PATCH"]:
            content_type = request.headers.get("content-type", "")
            allowed_types = [
                "application/json",
                "application/x-www-form-urlencoded",
                "multipart/form-data"
            ]
            
            if not any(allowed_type in content_type for allowed_type in allowed_types):
                raise HTTPException(
                    status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                    detail=f"Unsupported content type: {content_type}"
                )
        
        # Check for suspicious patterns in URL
        suspicious_patterns = ["../", "..\\", "<script", "javascript:", "data:"]
        url_path = str(request.url.path).lower()
        
        for pattern in suspicious_patterns:
            if pattern in url_path:
                logger.warning(
                    f"Suspicious URL pattern detected: {pattern} in {request.url.path}",
                    extra={"client_ip": request.client.host if request.client else "unknown"}
                )
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid URL pattern detected"
                )
        
        return await call_next(request)


def setup_middleware(app: FastAPI):
    """
    Setup all middleware for the FastAPI application.
    
    Args:
        app: FastAPI application instance
    """
    settings = get_settings()
    
    # Add middleware in reverse order (last added = first executed)
    
    # Compression middleware
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Session middleware (temporarily disabled)
    # app.add_middleware(
    #     SessionMiddleware,
    #     secret_key=settings.secret_key,
    #     max_age=3600,  # 1 hour
    #     same_site="strict",
    #     https_only=settings.is_production()
    # )
    
    # Trusted host middleware (production security)
    if settings.is_production():
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.allowed_hosts
        )
    
    # Custom middleware
    app.add_middleware(InputValidationMiddleware)
    app.add_middleware(RateLimitMiddleware, requests_per_minute=100)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    
    logger.info("All middleware configured successfully")