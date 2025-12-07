"""Tests for error handling and resilience infrastructure."""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from src.multi_agent_extractor.utils import (
    ErrorHandler,
    CircuitBreaker,
    TransientError,
    PermanentError,
    ValidationError,
    CircuitBreakerError,
    CircuitState,
    with_retry,
)


class TestExceptions:
    """Test custom exception classes."""
    
    def test_transient_error(self):
        """Test TransientError can be raised and caught."""
        with pytest.raises(TransientError):
            raise TransientError("Temporary failure")
    
    def test_permanent_error(self):
        """Test PermanentError can be raised and caught."""
        with pytest.raises(PermanentError):
            raise PermanentError("Permanent failure")
    
    def test_validation_error(self):
        """Test ValidationError can be raised and caught."""
        with pytest.raises(ValidationError):
            raise ValidationError("Invalid data")


class TestCircuitBreaker:
    """Test CircuitBreaker functionality."""
    
    def test_circuit_breaker_closed_state(self):
        """Test circuit breaker starts in closed state."""
        cb = CircuitBreaker(failure_threshold=3)
        assert cb.get_state() == CircuitState.CLOSED
        assert cb.is_available() is True
    
    def test_circuit_breaker_opens_after_failures(self):
        """Test circuit breaker opens after threshold failures."""
        cb = CircuitBreaker(failure_threshold=3)
        
        def failing_func():
            raise Exception("Test failure")
        
        # Trigger failures
        for _ in range(3):
            with pytest.raises(Exception):
                cb.call(failing_func)
        
        # Circuit should be open
        assert cb.get_state() == CircuitState.OPEN
        
        # Next call should raise CircuitBreakerError
        with pytest.raises(CircuitBreakerError):
            cb.call(failing_func)
    
    def test_circuit_breaker_success_resets_failures(self):
        """Test successful calls reset failure count."""
        cb = CircuitBreaker(failure_threshold=3)
        
        def sometimes_failing_func(should_fail):
            if should_fail:
                raise Exception("Test failure")
            return "success"
        
        # Two failures
        for _ in range(2):
            with pytest.raises(Exception):
                cb.call(sometimes_failing_func, True)
        
        # Success should reset
        result = cb.call(sometimes_failing_func, False)
        assert result == "success"
        assert cb.failure_count == 0
    
    def test_circuit_breaker_manual_reset(self):
        """Test manual reset of circuit breaker."""
        cb = CircuitBreaker(failure_threshold=2)
        
        def failing_func():
            raise Exception("Test failure")
        
        # Open the circuit
        for _ in range(2):
            with pytest.raises(Exception):
                cb.call(failing_func)
        
        assert cb.get_state() == CircuitState.OPEN
        
        # Manual reset
        cb.reset()
        assert cb.get_state() == CircuitState.CLOSED
        assert cb.failure_count == 0


class TestErrorHandler:
    """Test ErrorHandler functionality."""
    
    def test_error_classification_transient(self):
        """Test classification of transient errors."""
        handler = ErrorHandler()
        
        # Custom transient error
        should_retry, category = handler.classify_error(TransientError("timeout"))
        assert should_retry is True
        assert category == "transient"
        
        # Generic timeout error
        should_retry, category = handler.classify_error(Exception("Connection timeout"))
        assert should_retry is True
    
    def test_error_classification_permanent(self):
        """Test classification of permanent errors."""
        handler = ErrorHandler()
        
        # Custom permanent error
        should_retry, category = handler.classify_error(PermanentError("invalid"))
        assert should_retry is False
        assert category == "permanent"
        
        # Validation error
        should_retry, category = handler.classify_error(ValidationError("bad data"))
        assert should_retry is False
        
        # Generic auth error
        should_retry, category = handler.classify_error(Exception("401 unauthorized"))
        assert should_retry is False
    
    def test_calculate_delay_exponential_backoff(self):
        """Test exponential backoff delay calculation."""
        handler = ErrorHandler(base_delay=1.0, exponential_base=2.0, jitter=False)
        
        # Test exponential growth
        assert handler.calculate_delay(0) == 1.0
        assert handler.calculate_delay(1) == 2.0
        assert handler.calculate_delay(2) == 4.0
        assert handler.calculate_delay(3) == 8.0
    
    def test_calculate_delay_max_limit(self):
        """Test delay respects maximum limit."""
        handler = ErrorHandler(base_delay=10.0, max_delay=30.0, jitter=False)
        
        # Should cap at max_delay
        assert handler.calculate_delay(5) == 30.0
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_success(self):
        """Test successful execution without retries."""
        handler = ErrorHandler()
        
        async def successful_func():
            return "success"
        
        result = await handler.execute_with_retry(successful_func)
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_transient_then_success(self):
        """Test retry on transient error then success."""
        handler = ErrorHandler(max_retries=3, base_delay=0.01)
        
        call_count = 0
        
        async def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise TransientError("Temporary failure")
            return "success"
        
        result = await handler.execute_with_retry(flaky_func, operation_name="test")
        assert result == "success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_permanent_error_no_retry(self):
        """Test no retry on permanent error."""
        handler = ErrorHandler(max_retries=3)
        
        call_count = 0
        
        async def permanent_failure_func():
            nonlocal call_count
            call_count += 1
            raise PermanentError("Permanent failure")
        
        with pytest.raises(PermanentError):
            await handler.execute_with_retry(permanent_failure_func)
        
        # Should only be called once (no retries)
        assert call_count == 1
    
    @pytest.mark.asyncio
    async def test_execute_with_retry_exhausted(self):
        """Test all retries exhausted."""
        handler = ErrorHandler(max_retries=2, base_delay=0.01)
        
        call_count = 0
        
        async def always_failing_func():
            nonlocal call_count
            call_count += 1
            raise TransientError("Always fails")
        
        with pytest.raises(TransientError):
            await handler.execute_with_retry(always_failing_func)
        
        # Should be called max_retries + 1 times
        assert call_count == 3
    
    def test_execute_with_retry_sync(self):
        """Test synchronous retry execution."""
        handler = ErrorHandler(max_retries=2, base_delay=0.01)
        
        call_count = 0
        
        def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise TransientError("Temporary failure")
            return "success"
        
        result = handler.execute_with_retry_sync(flaky_func)
        assert result == "success"
        assert call_count == 2
    
    def test_get_circuit_breaker(self):
        """Test circuit breaker creation and retrieval."""
        handler = ErrorHandler()
        
        cb1 = handler.get_circuit_breaker("test_service")
        cb2 = handler.get_circuit_breaker("test_service")
        
        # Should return same instance
        assert cb1 is cb2
        assert cb1.name == "test_service"


class TestWithRetryDecorator:
    """Test with_retry decorator."""
    
    @pytest.mark.asyncio
    async def test_decorator_success(self):
        """Test decorator on successful function."""
        
        @with_retry(max_retries=2, base_delay=0.01)
        async def successful_func():
            return "success"
        
        result = await successful_func()
        assert result == "success"
    
    @pytest.mark.asyncio
    async def test_decorator_with_retry(self):
        """Test decorator retries on failure."""
        call_count = 0
        
        @with_retry(max_retries=3, base_delay=0.01)
        async def flaky_func():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise TransientError("Temporary failure")
            return "success"
        
        result = await flaky_func()
        assert result == "success"
        assert call_count == 2
