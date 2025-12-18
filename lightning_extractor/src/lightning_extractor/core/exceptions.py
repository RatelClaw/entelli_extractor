"""
Custom exceptions for the Lightning Data Extractor System.

Provides a hierarchy of exceptions for proper error classification and handling.
"""

from typing import Optional


class LightningExtractorError(Exception):
    """Base exception for all Lightning Extractor errors."""
    
    def __init__(self, message: str, error_code: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


class TransientError(LightningExtractorError):
    """Error that is temporary and may succeed on retry.
    
    Examples:
    - Network timeouts
    - Rate limiting
    - Temporary service unavailability
    - Database connection issues
    """
    pass


class PermanentError(LightningExtractorError):
    """Error that is permanent and will not succeed on retry.
    
    Examples:
    - Invalid API keys
    - Malformed input data
    - Schema validation failures
    - Permission denied
    """
    pass


class CircuitBreakerOpenError(LightningExtractorError):
    """Error raised when circuit breaker is open."""
    
    def __init__(self, service_name: str, message: Optional[str] = None):
        self.service_name = service_name
        default_message = f"Circuit breaker is open for service: {service_name}"
        super().__init__(message or default_message, "CIRCUIT_BREAKER_OPEN")


class ValidationError(PermanentError):
    """Error in data validation."""
    pass


class ConfigurationError(PermanentError):
    """Error in system configuration."""
    pass


class ExtractionError(LightningExtractorError):
    """Error during data extraction process."""
    pass


class SynthesisError(LightningExtractorError):
    """Error during output synthesis."""
    pass


class RateLimitError(TransientError):
    """Error when rate limit is exceeded."""
    
    def __init__(self, message: str, service: str, retry_after: Optional[int] = None):
        super().__init__(message, "RATE_LIMIT")
        self.service = service
        self.retry_after = retry_after


class TimeoutError(TransientError):
    """Error when operation times out."""
    pass


class ConnectionError(TransientError):
    """Error in network or database connections."""
    pass


class AuthenticationError(PermanentError):
    """Error in authentication or authorization."""
    pass