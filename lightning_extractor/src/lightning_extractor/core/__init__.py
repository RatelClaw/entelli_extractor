"""
Core module containing fundamental interfaces, models, and base classes.
"""

from .models import (
    ExtractionIntent,
    TargetSector,
    SourceType,
    PerformanceRequirements,
    StructuredSource,
    UnstructuredSource,
    ChatSource,
    DataSources,
    ExtractionRequest,
    ExtractionContext,
    FieldResult,
    ValidationResult,
    SynthesisResult,
    ExtractionResult,
)

from .interfaces import (
    BaseExtractor,
    QueryGenerator,
    RequestOrchestrator,
)

from .exceptions import (
    LightningExtractorError,
    TransientError,
    PermanentError,
    CircuitBreakerOpenError,
    ValidationError,
    ConfigurationError,
    ExtractionError,
    SynthesisError,
    RateLimitError,
    TimeoutError,
    ConnectionError,
    AuthenticationError,
)

from .circuit_breaker import (
    CircuitBreaker,
    CircuitBreakerState,
    CircuitBreakerConfig,
)

from .retry_strategy import (
    RetryConfig,
    RetryStrategy,
    ExponentialBackoffStrategy,
    LinearBackoffStrategy,
    FixedDelayStrategy,
    RetryExecutor,
)

from .error_handler import (
    LightningErrorHandler,
)

from .resilience import (
    SystemHealth,
    HealthMetrics,
    StabilityConfig,
    SystemStabilityMonitor,
    ErrorClassifier,
)

from .recovery_manager import (
    RecoveryAction,
    RecoveryPlan,
    RecoveryManager,
)

__all__ = [
    # Models
    "ExtractionIntent",
    "TargetSector", 
    "SourceType",
    "PerformanceRequirements",
    "StructuredSource",
    "UnstructuredSource",
    "ChatSource",
    "DataSources",
    "ExtractionRequest",
    "ExtractionContext",
    "FieldResult",
    "ValidationResult",
    "SynthesisResult",
    "ExtractionResult",
    
    # Interfaces
    "BaseExtractor",
    "QueryGenerator",
    "RequestOrchestrator",
    
    # Exceptions
    "LightningExtractorError",
    "TransientError",
    "PermanentError",
    "CircuitBreakerOpenError",
    "ValidationError",
    "ConfigurationError",
    "ExtractionError",
    "SynthesisError",
    "RateLimitError",
    "TimeoutError",
    "ConnectionError",
    "AuthenticationError",
    
    # Circuit Breaker
    "CircuitBreaker",
    "CircuitBreakerState",
    "CircuitBreakerConfig",
    
    # Retry Strategy
    "RetryConfig",
    "RetryStrategy",
    "ExponentialBackoffStrategy",
    "LinearBackoffStrategy",
    "FixedDelayStrategy",
    "RetryExecutor",
    
    # Error Handler
    "LightningErrorHandler",
    
    # Resilience
    "SystemHealth",
    "HealthMetrics",
    "StabilityConfig",
    "SystemStabilityMonitor",
    "ErrorClassifier",
    
    # Recovery Manager
    "RecoveryAction",
    "RecoveryPlan",
    "RecoveryManager",
]