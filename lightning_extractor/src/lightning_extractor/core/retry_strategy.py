"""
Retry strategies with exponential backoff and jitter.

Provides configurable retry mechanisms for handling transient failures.
"""

import asyncio
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Callable, Any, Type
import logging

from .exceptions import TransientError, PermanentError

logger = logging.getLogger(__name__)


@dataclass
class RetryConfig:
    """Configuration for retry strategies."""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    backoff_multiplier: float = 1.0


class RetryStrategy(ABC):
    """Abstract base class for retry strategies."""
    
    @abstractmethod
    def calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate delay for given attempt."""
        pass
    
    @abstractmethod
    def should_retry(self, exception: Exception, attempt: int, config: RetryConfig) -> bool:
        """Determine if operation should be retried."""
        pass


class ExponentialBackoffStrategy(RetryStrategy):
    """Exponential backoff retry strategy with jitter."""
    
    def calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate exponential backoff delay with optional jitter."""
        # Calculate base exponential delay
        delay = min(
            config.base_delay * (config.exponential_base ** attempt) * config.backoff_multiplier,
            config.max_delay
        )
        
        # Add jitter to prevent thundering herd
        if config.jitter:
            jitter_factor = 0.5 + random.random() * 0.5  # 0.5 to 1.0
            delay *= jitter_factor
        
        return max(0.0, delay)
    
    def should_retry(self, exception: Exception, attempt: int, config: RetryConfig) -> bool:
        """Determine if exception is retryable and within attempt limits."""
        # Don't retry if max attempts reached
        if attempt >= config.max_attempts:
            return False
        
        # Only retry transient errors
        return isinstance(exception, TransientError)


class LinearBackoffStrategy(RetryStrategy):
    """Linear backoff retry strategy."""
    
    def calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate linear backoff delay."""
        delay = min(
            config.base_delay * attempt * config.backoff_multiplier,
            config.max_delay
        )
        
        if config.jitter:
            jitter_factor = 0.8 + random.random() * 0.4  # 0.8 to 1.2
            delay *= jitter_factor
        
        return max(0.0, delay)
    
    def should_retry(self, exception: Exception, attempt: int, config: RetryConfig) -> bool:
        """Determine if exception is retryable and within attempt limits."""
        if attempt >= config.max_attempts:
            return False
        return isinstance(exception, TransientError)


class FixedDelayStrategy(RetryStrategy):
    """Fixed delay retry strategy."""
    
    def calculate_delay(self, attempt: int, config: RetryConfig) -> float:
        """Calculate fixed delay with optional jitter."""
        delay = config.base_delay
        
        if config.jitter:
            jitter_factor = 0.8 + random.random() * 0.4  # 0.8 to 1.2
            delay *= jitter_factor
        
        return max(0.0, delay)
    
    def should_retry(self, exception: Exception, attempt: int, config: RetryConfig) -> bool:
        """Determine if exception is retryable and within attempt limits."""
        if attempt >= config.max_attempts:
            return False
        return isinstance(exception, TransientError)


class RetryExecutor:
    """Executes operations with retry logic."""
    
    def __init__(
        self,
        strategy: Optional[RetryStrategy] = None,
        config: Optional[RetryConfig] = None
    ):
        self.strategy = strategy or ExponentialBackoffStrategy()
        self.config = config or RetryConfig()
    
    async def execute(
        self,
        func: Callable,
        *args,
        operation_name: str = "operation",
        **kwargs
    ) -> Any:
        """Execute function with retry logic."""
        last_exception = None
        
        for attempt in range(self.config.max_attempts):
            try:
                start_time = time.time()
                result = await func(*args, **kwargs)
                
                execution_time = time.time() - start_time
                if attempt > 0:
                    logger.info(
                        f"Operation '{operation_name}' succeeded on attempt {attempt + 1} "
                        f"after {execution_time:.3f}s"
                    )
                
                return result
                
            except Exception as e:
                last_exception = e
                execution_time = time.time() - start_time
                
                # Check if we should retry
                if not self.strategy.should_retry(e, attempt, self.config):
                    logger.error(
                        f"Operation '{operation_name}' failed permanently on attempt {attempt + 1}: {e}"
                    )
                    raise
                
                # Don't sleep on the last attempt
                if attempt == self.config.max_attempts - 1:
                    logger.error(
                        f"Operation '{operation_name}' failed after {self.config.max_attempts} attempts: {e}"
                    )
                    raise
                
                # Calculate delay and wait
                delay = self.strategy.calculate_delay(attempt, self.config)
                
                logger.warning(
                    f"Operation '{operation_name}' failed on attempt {attempt + 1} "
                    f"after {execution_time:.3f}s, retrying in {delay:.2f}s: {e}"
                )
                
                await asyncio.sleep(delay)
        
        # This should never be reached, but just in case
        if last_exception:
            raise last_exception
        else:
            raise RuntimeError(f"Operation '{operation_name}' failed without exception")
    
    def classify_error(self, error: Exception) -> tuple[bool, str]:
        """Classify error as transient or permanent.
        
        Returns:
            Tuple of (is_transient, error_category)
        """
        # Already classified custom exceptions
        if isinstance(error, TransientError):
            return True, "transient"
        elif isinstance(error, PermanentError):
            return False, "permanent"
        
        # Classify common exception types
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        # Network and connection errors (usually transient)
        if any(keyword in error_message for keyword in [
            "timeout", "connection", "network", "socket", "dns",
            "temporary", "unavailable", "overloaded", "rate limit"
        ]):
            return True, "network"
        
        # HTTP status codes
        if hasattr(error, 'status_code'):
            status_code = getattr(error, 'status_code')
            if status_code in [429, 502, 503, 504]:  # Rate limit, bad gateway, service unavailable, gateway timeout
                return True, "http_transient"
            elif status_code in [400, 401, 403, 404]:  # Bad request, unauthorized, forbidden, not found
                return False, "http_permanent"
        
        # Authentication and authorization (permanent)
        if any(keyword in error_message for keyword in [
            "unauthorized", "forbidden", "authentication", "permission",
            "invalid key", "invalid token", "access denied"
        ]):
            return False, "auth"
        
        # Validation errors (permanent)
        if any(keyword in error_message for keyword in [
            "validation", "invalid", "malformed", "parse error",
            "schema", "format"
        ]):
            return False, "validation"
        
        # Default to transient for unknown errors (safer for retry)
        logger.warning(f"Unknown error type '{error_type}', treating as transient: {error}")
        return True, "unknown"