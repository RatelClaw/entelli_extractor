"""
Lightning-fast error handler with circuit breakers and retry strategies.

Provides centralized error handling with intelligent retry logic, circuit breaker
protection, and graceful degradation for the Lightning Data Extractor System.
"""

import asyncio
import time
from typing import Dict, Optional, Callable, Any, Union
import logging

from .circuit_breaker import CircuitBreaker, CircuitBreakerConfig, CircuitBreakerState
from .retry_strategy import (
    RetryExecutor, 
    RetryConfig, 
    RetryStrategy,
    ExponentialBackoffStrategy,
    LinearBackoffStrategy,
    FixedDelayStrategy
)
from .exceptions import (
    LightningExtractorError,
    TransientError,
    PermanentError,
    CircuitBreakerOpenError,
    TimeoutError,
    RateLimitError
)
from .models import ExtractionContext, FieldResult

logger = logging.getLogger(__name__)


class LightningErrorHandler:
    """Lightning-fast error handler with circuit breakers and retry strategies.
    
    Provides:
    - Circuit breaker pattern for external service dependencies
    - Intelligent retry strategies with exponential backoff
    - Graceful degradation and partial result delivery
    - Error classification and appropriate handling
    """
    
    def __init__(self):
        self.circuit_breakers: Dict[str, CircuitBreaker] = {}
        self.retry_executors: Dict[str, RetryExecutor] = {}
        self.default_retry_config = RetryConfig(
            max_attempts=3,
            base_delay=1.0,
            max_delay=30.0,
            exponential_base=2.0,
            jitter=True
        )
        self.default_circuit_config = CircuitBreakerConfig(
            failure_threshold=5,
            recovery_timeout=30.0,
            success_threshold=3,
            timeout=10.0
        )
        
        # Performance metrics
        self.total_operations = 0
        self.successful_operations = 0
        self.failed_operations = 0
        self.circuit_breaker_trips = 0
        
        logger.info("Lightning error handler initialized")
    
    def get_circuit_breaker(
        self,
        service_name: str,
        config: Optional[CircuitBreakerConfig] = None
    ) -> CircuitBreaker:
        """Get or create circuit breaker for service."""
        if service_name not in self.circuit_breakers:
            self.circuit_breakers[service_name] = CircuitBreaker(
                name=service_name,
                config=config or self.default_circuit_config
            )
        return self.circuit_breakers[service_name]
    
    def get_retry_executor(
        self,
        operation_type: str,
        strategy: Optional[RetryStrategy] = None,
        config: Optional[RetryConfig] = None
    ) -> RetryExecutor:
        """Get or create retry executor for operation type."""
        if operation_type not in self.retry_executors:
            self.retry_executors[operation_type] = RetryExecutor(
                strategy=strategy or ExponentialBackoffStrategy(),
                config=config or self.default_retry_config
            )
        return self.retry_executors[operation_type]
    
    async def execute_with_resilience(
        self,
        operation: Callable,
        context: ExtractionContext,
        *args,
        operation_name: str = "operation",
        service_name: Optional[str] = None,
        retry_config: Optional[RetryConfig] = None,
        circuit_config: Optional[CircuitBreakerConfig] = None,
        enable_circuit_breaker: bool = True,
        enable_retry: bool = True,
        **kwargs
    ) -> Any:
        """Execute operation with circuit breaker and retry logic.
        
        Args:
            operation: Async function to execute
            context: Extraction context for logging and metrics
            operation_name: Name for logging and metrics
            service_name: Service name for circuit breaker (defaults to operation_name)
            retry_config: Custom retry configuration
            circuit_config: Custom circuit breaker configuration
            enable_circuit_breaker: Whether to use circuit breaker
            enable_retry: Whether to use retry logic
            *args, **kwargs: Arguments passed to operation
            
        Returns:
            Result of the operation
            
        Raises:
            CircuitBreakerOpenError: When circuit breaker is open
            PermanentError: For non-retryable errors
            TransientError: When all retry attempts are exhausted
        """
        self.total_operations += 1
        service_name = service_name or operation_name
        start_time = time.time()
        
        try:
            # Get circuit breaker if enabled
            circuit_breaker = None
            if enable_circuit_breaker:
                circuit_breaker = self.get_circuit_breaker(service_name, circuit_config)
                
                # Check if circuit breaker allows execution
                if not circuit_breaker.can_execute():
                    self.circuit_breaker_trips += 1
                    raise CircuitBreakerOpenError(
                        service_name,
                        f"Circuit breaker is open for service '{service_name}'"
                    )
            
            # Execute with retry if enabled
            if enable_retry:
                retry_executor = self.get_retry_executor(
                    operation_name,
                    config=retry_config
                )
                
                if circuit_breaker:
                    # Execute with both circuit breaker and retry
                    result = await retry_executor.execute(
                        lambda: circuit_breaker.execute(operation, *args, **kwargs),
                        operation_name=f"{service_name}.{operation_name}"
                    )
                else:
                    # Execute with retry only
                    result = await retry_executor.execute(
                        operation,
                        *args,
                        operation_name=operation_name,
                        **kwargs
                    )
            else:
                # Execute with circuit breaker only or direct execution
                if circuit_breaker:
                    result = await circuit_breaker.execute(operation, *args, **kwargs)
                else:
                    result = await operation(*args, **kwargs)
            
            # Record success
            self.successful_operations += 1
            execution_time = time.time() - start_time
            
            logger.debug(
                f"Operation '{operation_name}' succeeded in {execution_time:.3f}s "
                f"for request {context.request_id}"
            )
            
            return result
            
        except Exception as e:
            self.failed_operations += 1
            execution_time = time.time() - start_time
            
            logger.error(
                f"Operation '{operation_name}' failed after {execution_time:.3f}s "
                f"for request {context.request_id}: {e}"
            )
            
            # Re-raise the exception
            raise
    
    async def execute_with_graceful_degradation(
        self,
        primary_operation: Callable,
        fallback_operation: Optional[Callable],
        context: ExtractionContext,
        field_name: str,
        *args,
        operation_name: str = "operation",
        **kwargs
    ) -> FieldResult:
        """Execute operation with graceful degradation to fallback.
        
        Args:
            primary_operation: Primary operation to try
            fallback_operation: Fallback operation if primary fails
            context: Extraction context
            field_name: Name of field being extracted
            operation_name: Name for logging
            *args, **kwargs: Arguments for operations
            
        Returns:
            FieldResult with data or error information
        """
        try:
            # Try primary operation with full resilience
            result = await self.execute_with_resilience(
                primary_operation,
                context,
                *args,
                operation_name=f"{operation_name}_primary",
                **kwargs
            )
            
            return FieldResult(
                field_name=field_name,
                data=result,
                confidence=0.9,  # High confidence for primary operation
                source=f"{operation_name}_primary",
                execution_time=None,
                error=None
            )
            
        except Exception as primary_error:
            logger.warning(
                f"Primary operation '{operation_name}' failed for field '{field_name}': {primary_error}"
            )
            
            # Try fallback operation if available
            if fallback_operation:
                try:
                    fallback_result = await self.execute_with_resilience(
                        fallback_operation,
                        context,
                        *args,
                        operation_name=f"{operation_name}_fallback",
                        enable_circuit_breaker=False,  # Don't use circuit breaker for fallback
                        **kwargs
                    )
                    
                    logger.info(
                        f"Fallback operation succeeded for field '{field_name}' "
                        f"after primary failure"
                    )
                    
                    return FieldResult(
                        field_name=field_name,
                        data=fallback_result,
                        confidence=0.6,  # Lower confidence for fallback
                        source=f"{operation_name}_fallback",
                        execution_time=None,
                        error=f"Primary failed: {str(primary_error)}"
                    )
                    
                except Exception as fallback_error:
                    logger.error(
                        f"Both primary and fallback operations failed for field '{field_name}': "
                        f"Primary: {primary_error}, Fallback: {fallback_error}"
                    )
            
            # Return error result if no fallback or fallback failed
            return FieldResult(
                field_name=field_name,
                data=None,
                confidence=0.0,
                source=f"{operation_name}_failed",
                execution_time=None,
                error=str(primary_error)
            )
    
    def classify_error(self, error: Exception) -> tuple[bool, str]:
        """Classify error as transient or permanent.
        
        Returns:
            Tuple of (is_transient, error_category)
        """
        # Use retry executor's classification logic
        retry_executor = self.get_retry_executor("default")
        return retry_executor.classify_error(error)
    
    def get_circuit_breaker_stats(self) -> Dict[str, dict]:
        """Get statistics for all circuit breakers."""
        return {
            name: breaker.get_stats()
            for name, breaker in self.circuit_breakers.items()
        }
    
    def get_error_handler_stats(self) -> dict:
        """Get overall error handler statistics."""
        success_rate = (
            self.successful_operations / self.total_operations
            if self.total_operations > 0 else 0.0
        )
        
        return {
            "total_operations": self.total_operations,
            "successful_operations": self.successful_operations,
            "failed_operations": self.failed_operations,
            "success_rate": success_rate,
            "circuit_breaker_trips": self.circuit_breaker_trips,
            "active_circuit_breakers": len(self.circuit_breakers),
            "circuit_breaker_states": {
                name: breaker.state.name
                for name, breaker in self.circuit_breakers.items()
            }
        }
    
    def reset_circuit_breaker(self, service_name: str) -> bool:
        """Reset specific circuit breaker.
        
        Returns:
            True if circuit breaker was reset, False if not found
        """
        if service_name in self.circuit_breakers:
            self.circuit_breakers[service_name].reset()
            logger.info(f"Circuit breaker '{service_name}' manually reset")
            return True
        return False
    
    def reset_all_circuit_breakers(self) -> int:
        """Reset all circuit breakers.
        
        Returns:
            Number of circuit breakers reset
        """
        count = 0
        for breaker in self.circuit_breakers.values():
            breaker.reset()
            count += 1
        
        logger.info(f"All {count} circuit breakers manually reset")
        return count