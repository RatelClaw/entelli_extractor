"""Custom exception classes for the multi-agent extractor system."""


class ExtractorError(Exception):
    """Base exception for all extractor errors."""
    pass


class TransientError(ExtractorError):
    """Error that is temporary and may succeed on retry.
    
    Examples:
    - Network timeouts
    - Rate limiting
    - Temporary service unavailability
    - Database connection issues
    """
    pass


class PermanentError(ExtractorError):
    """Error that is permanent and will not succeed on retry.
    
    Examples:
    - Invalid API keys
    - Malformed input data
    - Missing required files
    - Schema validation failures
    """
    pass


class ValidationError(ExtractorError):
    """Error related to data validation.
    
    Examples:
    - Invalid request schema
    - Missing required fields
    - Type mismatches
    - Constraint violations
    """
    pass


class CircuitBreakerError(ExtractorError):
    """Error raised when circuit breaker is open."""
    pass
