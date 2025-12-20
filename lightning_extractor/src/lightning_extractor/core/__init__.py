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
    ProcessingMode,
    FieldSpec,
    DerivedFieldSpec,
    DesiredOutputSchema,
    SimpleExtractionRequest,
    QualityRequirements,
    ProcessingContext,
    ProcessingResult,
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
    UserDataNotFoundError,
    ProcessingModeError,
    SectorMismatchError,
    ProcessingError,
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

from .processing_mode_selector import (
    ProcessingModeSelector,
)

from .simple_request_handler import (
    SimpleRequestHandler,
)

from .flexible_data_loader import (
    FlexibleDataLoader,
    FileOrganizer,
    DataParser,
    DataFile,
    LoadedDataSources,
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
    "ProcessingMode",
    "FieldSpec",
    "DerivedFieldSpec",
    "DesiredOutputSchema",
    "SimpleExtractionRequest",
    "QualityRequirements",
    "ProcessingContext",
    "ProcessingResult",
    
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
    "UserDataNotFoundError",
    "ProcessingModeError",
    "SectorMismatchError",
    "ProcessingError",
    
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
    
    # Processing Mode Selector
    "ProcessingModeSelector",
    
    # Simple Request Handler
    "SimpleRequestHandler",
    
    # Flexible Data Loader
    "FlexibleDataLoader",
    "FileOrganizer",
    "DataParser",
    "DataFile",
    "LoadedDataSources",
]