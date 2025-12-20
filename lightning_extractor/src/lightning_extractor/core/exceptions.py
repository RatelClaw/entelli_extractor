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


class UserDataNotFoundError(PermanentError):
    """Error when user-specific data is not found."""
    
    def __init__(self, user_id: str, message: Optional[str] = None):
        self.user_id = user_id
        default_message = f"User data not found for user_id: {user_id}"
        super().__init__(message or default_message, "USER_DATA_NOT_FOUND")


class ProcessingModeError(PermanentError):
    """Error in processing mode selection or validation."""
    
    def __init__(self, message: str, mode: Optional[str] = None):
        super().__init__(message, "PROCESSING_MODE_ERROR")
        self.mode = mode


class SectorMismatchError(PermanentError):
    """Error when data doesn't match requested sector."""
    
    def __init__(self, message: str, requested_sector: Optional[str] = None, detected_sectors: Optional[list] = None):
        super().__init__(message, "SECTOR_MISMATCH")
        self.requested_sector = requested_sector
        self.detected_sectors = detected_sectors or []


class ProcessingError(LightningExtractorError):
    """Error during request processing."""
    
    def __init__(self, message: str, request_id: Optional[str] = None, stage: Optional[str] = None):
        super().__init__(message, "PROCESSING_ERROR")
        self.request_id = request_id
        self.stage = stage