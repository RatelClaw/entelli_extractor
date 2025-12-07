"""
Middleware components for the FastAPI application.

This module implements rate limiting and other middleware functionality.
"""

from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from typing import Dict, Tuple
import time
import logging

from ..config.settings import get_config

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using in-memory storage.
    
    Tracks requests per client and enforces rate limits.
    For production, this should use Redis for distributed rate limiting.
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.config = get_config()
        # In-memory storage: {client_id: [(timestamp, count), ...]}
        self.request_counts: Dict[str, list] = {}
        self.window_size = 60  # 1 minute window
    
    def _get_client_id(self, request: Request) -> str:
        """
        Extract client identifier from request.
        
        Uses API key if present, otherwise falls back to IP address.
        This enables per-API-key rate limiting as required.
        
        Args:
            request: FastAPI request object
        
        Returns:
            str: Client identifier
        
        Requirements: 10.5 (rate limiting per API key)
        """
        # Check for API key in headers
        api_key = request.headers.get(self.config.api_key_header)
        if api_key:
            # Use first 16 chars of API key for identification
            # This provides per-API-key rate limiting
            api_key_prefix = api_key[:16] if len(api_key) > 16 else api_key
            return f"api_key:{api_key_prefix}"
        
        # Fall back to IP address
        client_ip = request.client.host if request.client else "unknown"
        return f"ip:{client_ip}"
    
    def _clean_old_requests(self, client_id: str, current_time: float) -> None:
        """
        Remove request records older than the time window.
        
        Args:
            client_id: Client identifier
            current_time: Current timestamp
        """
        if client_id in self.request_counts:
            cutoff_time = current_time - self.window_size
            self.request_counts[client_id] = [
                (ts, count) for ts, count in self.request_counts[client_id]
                if ts > cutoff_time
            ]
    
    def _get_request_count(self, client_id: str, current_time: float) -> int:
        """
        Get the number of requests in the current window.
        
        Args:
            client_id: Client identifier
            current_time: Current timestamp
        
        Returns:
            int: Number of requests in the current window
        """
        if client_id not in self.request_counts:
            return 0
        
        return sum(count for _, count in self.request_counts[client_id])
    
    def _record_request(self, client_id: str, current_time: float) -> None:
        """
        Record a new request for the client.
        
        Args:
            client_id: Client identifier
            current_time: Current timestamp
        """
        if client_id not in self.request_counts:
            self.request_counts[client_id] = []
        
        self.request_counts[client_id].append((current_time, 1))
    
    async def dispatch(self, request: Request, call_next):
        """
        Process request and enforce rate limiting.
        
        Args:
            request: FastAPI request object
            call_next: Next middleware/handler in chain
        
        Returns:
            Response from the next handler
        
        Raises:
            HTTPException: If rate limit is exceeded
        """
        # Skip rate limiting for health check
        if request.url.path == "/api/v1/health":
            return await call_next(request)
        
        current_time = time.time()
        client_id = self._get_client_id(request)
        
        # Clean old requests
        self._clean_old_requests(client_id, current_time)
        
        # Check rate limit
        request_count = self._get_request_count(client_id, current_time)
        
        if request_count >= self.config.rate_limit_per_minute:
            logger.warning(f"Rate limit exceeded for client: {client_id}")
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Maximum {self.config.rate_limit_per_minute} requests per minute.",
                headers={"Retry-After": str(self.window_size)},
            )
        
        # Record this request
        self._record_request(client_id, current_time)
        
        # Add rate limit headers to response
        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.config.rate_limit_per_minute)
        response.headers["X-RateLimit-Remaining"] = str(
            self.config.rate_limit_per_minute - request_count - 1
        )
        response.headers["X-RateLimit-Reset"] = str(int(current_time + self.window_size))
        
        return response
