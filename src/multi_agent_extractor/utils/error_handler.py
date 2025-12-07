"""Error handler with retry logic and exponential backoff."""

import asyncio
import random
import logging
from typing import Callable, Any, Optional, Type, Tuple
from functools import wraps

from .exceptions import TransientError, PermanentError, ValidationError, ExtractorError
from .circuit_breaker import CircuitBreaker

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Handles errors with retry logic and exponential backoff.
    
    Provides retry mechanisms for transient errors while avoiding retries
    for permanent errors. Integrates with circuit breakers to prevent
    cascading failures.
    """
    
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0,
        jitter: bool = True
    ):
        """Initialize error handler.
        
        Args:
            max_retries: Maximum number of retry attempts
            base_delay: Initial delay between retries in seconds
            max_delay: Maximum delay between retries in seconds
            exponential_base: Base for exponential backoff calculation
            jitter: Whether to add random jitter to delays
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.circuit_breakers: dict[str, CircuitBreaker] = {}
    
    def classify_error(self, error: Exception) -> Tuple[bool, str]:
        """Classify error to determine if it should be retried.
        
        Args:
            error: Exception to classify
            
        Returns:
            Tuple of (should_retry, error_category)
        """
        # Already classified custom exceptions
        if isinstance(error, TransientError):
            return True, "transient"
        
        if isinstance(error, (PermanentError, ValidationError)):
            return False, "permanent"
        
        # Classify common exception types
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        # Network and timeout errors are transient
        transient_indicators = [
            "timeout",
            "connection",
            "network",
            "unavailable",
            "rate limit",
            "too many requests",
            "503",
            "504",
            "429"
        ]
        
        if any(indicator in error_message for indicator in transient_indicators):
            return True, "transient"
        
        # Authentication and validation errors are permanent
        permanent_indicators = [
            "authentication",
            "unauthorized",
            "forbidden",
            "invalid",
            "not found",
            "400",
            "401",
            "403",
            "404"
        ]
        
        if any(indicator in error_message for indicator in permanent_indicators):
            return False, "permanent"
        
        # Default: treat unknown errors as transient but log warning
        logger.warning(
            f"Unknown error type '{error_type}' classified as transient: {error_message}"
        )
        return True, "unknown"
    
    def calculate_delay(self, attempt: int) -> float:
        """Calculate delay for retry attempt with exponential backoff.
        
        Args:
            attempt: Current attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        delay = self.base_delay * (self.exponential_base ** attempt)
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            # Add random jitter (±25% of delay)
            jitter_amount = delay * 0.25
            delay += random.uniform(-jitter_amount, jitter_amount)
        
        return max(0, delay)
    
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        operation_name: str = "operation",
        circuit_breaker_name: Optional[str] = None,
        **kwargs
    ) -> Any:
        """Execute async function with retry logic.
        
        Args:
            func: Async function to execute
            *args: Positional arguments for function
            operation_name: Name for logging
            circuit_breaker_name: Optional circuit breaker to use
            **kwargs: Keyword arguments for function
            
        Returns:
            Result of function execution
            
        Raises:
            Exception: Last exception if all retries exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Use circuit breaker if specified
                if circuit_breaker_name:
                    circuit_breaker = self.get_circuit_breaker(circuit_breaker_name)
                    result = circuit_breaker.call(func, *args, **kwargs)
                    # Handle async functions
                    if asyncio.iscoroutine(result):
                        result = await result
                    return result
                else:
                    return await func(*args, **kwargs)
                    
            except Exception as e:
                last_exception = e
                should_retry, error_category = self.classify_error(e)
                
                # Log the error
                if attempt < self.max_retries:
                    log_level = logging.WARNING if should_retry else logging.ERROR
                    logger.log(
                        log_level,
                        f"{operation_name} failed (attempt {attempt + 1}/{self.max_retries + 1}): "
                        f"{type(e).__name__}: {str(e)} [category: {error_category}]"
                    )
                
                # Don't retry permanent errors
                if not should_retry:
                    logger.error(
                        f"{operation_name} failed with permanent error, not retrying"
                    )
                    raise
                
                # Don't retry if we've exhausted attempts
                if attempt >= self.max_retries:
                    logger.error(
                        f"{operation_name} failed after {self.max_retries + 1} attempts"
                    )
                    raise
                
                # Calculate delay and wait before retry
                delay = self.calculate_delay(attempt)
                logger.info(
                    f"Retrying {operation_name} in {delay:.2f} seconds "
                    f"(attempt {attempt + 2}/{self.max_retries + 1})"
                )
                await asyncio.sleep(delay)
        
        # Should not reach here, but raise last exception if we do
        if last_exception:
            raise last_exception
    
    def execute_with_retry_sync(
        self,
        func: Callable,
        *args,
        operation_name: str = "operation",
        circuit_breaker_name: Optional[str] = None,
        **kwargs
    ) -> Any:
        """Execute synchronous function with retry logic.
        
        Args:
            func: Synchronous function to execute
            *args: Positional arguments for function
            operation_name: Name for logging
            circuit_breaker_name: Optional circuit breaker to use
            **kwargs: Keyword arguments for function
            
        Returns:
            Result of function execution
            
        Raises:
            Exception: Last exception if all retries exhausted
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Use circuit breaker if specified
                if circuit_breaker_name:
                    circuit_breaker = self.get_circuit_breaker(circuit_breaker_name)
                    return circuit_breaker.call(func, *args, **kwargs)
                else:
                    return func(*args, **kwargs)
                    
            except Exception as e:
                last_exception = e
                should_retry, error_category = self.classify_error(e)
                
                # Log the error
                if attempt < self.max_retries:
                    log_level = logging.WARNING if should_retry else logging.ERROR
                    logger.log(
                        log_level,
                        f"{operation_name} failed (attempt {attempt + 1}/{self.max_retries + 1}): "
                        f"{type(e).__name__}: {str(e)} [category: {error_category}]"
                    )
                
                # Don't retry permanent errors
                if not should_retry:
                    logger.error(
                        f"{operation_name} failed with permanent error, not retrying"
                    )
                    raise
                
                # Don't retry if we've exhausted attempts
                if attempt >= self.max_retries:
                    logger.error(
                        f"{operation_name} failed after {self.max_retries + 1} attempts"
                    )
                    raise
                
                # Calculate delay and wait before retry
                delay = self.calculate_delay(attempt)
                logger.info(
                    f"Retrying {operation_name} in {delay:.2f} seconds "
                    f"(attempt {attempt + 2}/{self.max_retries + 1})"
                )
                import time
                time.sleep(delay)
        
        # Should not reach here, but raise last exception if we do
        if last_exception:
            raise last_exception
    
    def get_circuit_breaker(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0
    ) -> CircuitBreaker:
        """Get or create a circuit breaker.
        
        Args:
            name: Circuit breaker name
            failure_threshold: Number of failures before opening
            recovery_timeout: Seconds before attempting recovery
            
        Returns:
            CircuitBreaker instance
        """
        if name not in self.circuit_breakers:
            self.circuit_breakers[name] = CircuitBreaker(
                failure_threshold=failure_threshold,
                recovery_timeout=recovery_timeout,
                name=name
            )
        return self.circuit_breakers[name]
    
    def reset_circuit_breaker(self, name: str):
        """Reset a circuit breaker to closed state.
        
        Args:
            name: Circuit breaker name
        """
        if name in self.circuit_breakers:
            self.circuit_breakers[name].reset()
    
    def get_circuit_breaker_state(self, name: str) -> Optional[str]:
        """Get circuit breaker state.
        
        Args:
            name: Circuit breaker name
            
        Returns:
            Circuit breaker state or None if not found
        """
        if name in self.circuit_breakers:
            return self.circuit_breakers[name].get_state().value
        return None


def with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    operation_name: Optional[str] = None,
    circuit_breaker_name: Optional[str] = None
):
    """Decorator to add retry logic to async functions.
    
    Args:
        max_retries: Maximum number of retry attempts
        base_delay: Initial delay between retries
        operation_name: Name for logging (defaults to function name)
        circuit_breaker_name: Optional circuit breaker to use
    """
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            handler = ErrorHandler(max_retries=max_retries, base_delay=base_delay)
            op_name = operation_name or func.__name__
            return await handler.execute_with_retry(
                func,
                *args,
                operation_name=op_name,
                circuit_breaker_name=circuit_breaker_name,
                **kwargs
            )
        return wrapper
    return decorator
