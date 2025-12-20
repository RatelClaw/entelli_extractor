"""
Core data models and Pydantic schemas for the Lightning Data Extractor System.

All models follow strict validation rules and provide serialization capabilities
for API communication and data persistence.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union, AsyncIterator
from pydantic import BaseModel, Field, field_validator
import uuid


class ExtractionIntent(str, Enum):
    """Supported extraction intents."""
    PERSONA = "persona"
    KNOWLEDGE_GRAPH = "knowledge_graph"
    FINANCIAL_ANALYSIS = "financial_analysis"
    DOCUMENT_RAG = "document_rag"
    CUSTOM = "custom"


class TargetSector(str, Enum):
    """Supported target sectors."""
    HEALTHCARE = "healthcare"
    FINANCE = "finance"
    EDUCATION = "education"
    RETAIL = "retail"
    TECHNOLOGY = "technology"
    GENERAL = "general"


class SourceType(str, Enum):
    """Supported data source types."""
    # Structured
    CSV = "csv"
    JSON = "json"
    DATABASE_TABLE = "database_table"
    
    # Unstructured
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MARKDOWN = "markdown"
    
    # Chat
    JSON_CHAT = "json_chat"
    CONVERSATION_LOG = "conversation_log"


class PerformanceRequirements(BaseModel):
    """Performance requirements for extraction."""
    max_processing_time: int = Field(default=10, ge=1, le=300, description="Maximum processing time in seconds")
    streaming_enabled: bool = Field(default=True, description="Enable streaming results")
    cache_enabled: bool = Field(default=True, description="Enable intelligent caching")
    parallel_processing: bool = Field(default=True, description="Enable parallel processing")
    quality_threshold: float = Field(default=0.8, ge=0.0, le=1.0, description="Minimum quality threshold")


class StructuredSource(BaseModel):
    """Structured data source configuration."""
    source_id: str = Field(..., description="Unique identifier for the source")
    source_type: SourceType = Field(..., description="Type of structured source")
    connection_string: Optional[str] = Field(None, description="Database connection string")
    file_path: Optional[str] = Field(None, description="Path to file source")
    table_name: Optional[str] = Field(None, description="Database table name")
    schema_hint: Optional[Dict[str, str]] = Field(None, description="Schema hints for processing")
    
    @field_validator('source_type')
    @classmethod
    def validate_structured_type(cls, v):
        structured_types = {SourceType.CSV, SourceType.JSON, SourceType.DATABASE_TABLE}
        if v not in structured_types:
            raise ValueError(f"Invalid structured source type: {v}")
        return v


class UnstructuredSource(BaseModel):
    """Unstructured data source configuration."""
    source_id: str = Field(..., description="Unique identifier for the source")
    source_type: SourceType = Field(..., description="Type of unstructured source")
    file_path: str = Field(..., description="Path to the file")
    processing_hint: Optional[str] = Field(None, description="Processing hints for optimization")
    
    @field_validator('source_type')
    @classmethod
    def validate_unstructured_type(cls, v):
        unstructured_types = {SourceType.PDF, SourceType.DOCX, SourceType.TXT, SourceType.MARKDOWN}
        if v not in unstructured_types:
            raise ValueError(f"Invalid unstructured source type: {v}")
        return v


class ChatSource(BaseModel):
    """Chat data source configuration."""
    source_id: str = Field(..., description="Unique identifier for the source")
    source_type: SourceType = Field(..., description="Type of chat source")
    data: List[Dict[str, Any]] = Field(..., description="Chat data content")
    format_hint: Optional[str] = Field(None, description="Format hints for processing")
    
    @field_validator('source_type')
    @classmethod
    def validate_chat_type(cls, v):
        chat_types = {SourceType.JSON_CHAT, SourceType.CONVERSATION_LOG}
        if v not in chat_types:
            raise ValueError(f"Invalid chat source type: {v}")
        return v


class DataSources(BaseModel):
    """Collection of all data sources for extraction."""
    structured_sources: List[StructuredSource] = Field(default_factory=list)
    unstructured_sources: List[UnstructuredSource] = Field(default_factory=list)
    chat_sources: List[ChatSource] = Field(default_factory=list)
    
    def model_post_init(self, __context):
        """Validate that at least one source is provided."""
        total_sources = (
            len(self.structured_sources) +
            len(self.unstructured_sources) +
            len(self.chat_sources)
        )
        if total_sources == 0:
            raise ValueError("At least one data source must be provided")


class ExtractionRequest(BaseModel):
    """Main extraction request model."""
    request_id: Optional[str] = Field(None, description="Unique request identifier")
    extraction_intent: ExtractionIntent = Field(..., description="Type of extraction to perform")
    target_sector: TargetSector = Field(..., description="Target domain sector")
    extraction_instructions: Optional[str] = Field(None, description="Natural language extraction instructions")
    desired_output_schema: Dict[str, Any] = Field(..., description="Required output schema")
    optional_output_schema: Dict[str, Any] = Field(default_factory=dict, description="Optional output fields")
    data_sources: DataSources = Field(..., description="Data sources for extraction")
    performance_requirements: PerformanceRequirements = Field(default_factory=PerformanceRequirements)
    streaming_enabled: bool = Field(default=True, description="Enable streaming responses")
    
    def model_post_init(self, __context):
        """Generate request ID if not provided."""
        if self.request_id is None:
            self.request_id = str(uuid.uuid4())


class ExtractionContext(BaseModel):
    """Context for extraction processing."""
    request_id: str = Field(..., description="Unique request identifier")
    intent: ExtractionIntent = Field(..., description="Extraction intent")
    sector: TargetSector = Field(..., description="Target sector")
    instructions: Optional[str] = Field(None, description="Processing instructions")
    output_schema: Dict[str, Any] = Field(..., description="Required output schema")
    optional_schema: Dict[str, Any] = Field(default_factory=dict, description="Optional output schema")
    performance_requirements: PerformanceRequirements = Field(..., description="Performance requirements")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class FieldResult(BaseModel):
    """Result for a single extracted field."""
    field_name: str = Field(..., description="Name of the extracted field")
    data: Any = Field(..., description="Extracted data value")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in extraction")
    source: str = Field(..., description="Source of the data")
    execution_time: Optional[float] = Field(None, ge=0.0, description="Execution time in seconds")
    error: Optional[str] = Field(None, description="Error message if extraction failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ValidationResult(BaseModel):
    """Result of output validation."""
    is_complete: bool = Field(..., description="Whether all required fields are populated")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Overall quality score")
    missing_required_fields: List[str] = Field(default_factory=list, description="Missing required fields")
    populated_optional_fields: List[str] = Field(default_factory=list, description="Populated optional fields")
    quality_issues: List[str] = Field(default_factory=list, description="Identified quality issues")
    confidence_threshold_met: bool = Field(..., description="Whether confidence threshold is met")


class SynthesisResult(BaseModel):
    """Result of output synthesis."""
    request_id: str = Field(..., description="Request identifier")
    data: Dict[str, Any] = Field(..., description="Synthesized output data")
    confidence: Dict[str, float] = Field(..., description="Confidence scores per field")
    validation: ValidationResult = Field(..., description="Validation results")
    is_complete: bool = Field(..., description="Whether synthesis is complete")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Synthesis timestamp")
    sources: Dict[str, List[str]] = Field(default_factory=dict, description="Data sources per field")
    execution_metrics: Dict[str, Any] = Field(default_factory=dict, description="Performance metrics")


class ExtractionResult(BaseModel):
    """Final extraction result."""
    request_id: str = Field(..., description="Request identifier")
    status: str = Field(..., description="Extraction status")
    data: Dict[str, Any] = Field(..., description="Extracted data")
    confidence: Dict[str, float] = Field(..., description="Confidence scores")
    validation: ValidationResult = Field(..., description="Validation results")
    execution_time: float = Field(..., ge=0.0, description="Total execution time")
    sources_used: List[str] = Field(..., description="List of sources used")
    errors: List[str] = Field(default_factory=list, description="Any errors encountered")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


# Enhanced models for User Data Isolation feature

class ProcessingMode(str, Enum):
    """Processing modes for flexible data isolation."""
    USER_ISOLATED = "user_isolated"
    GENERAL = "general"
    GENERAL_WITH_WARNING = "general_with_warning"
    HYBRID = "hybrid"


class FieldSpec(BaseModel):
    """Specification for a field in desired output schema."""
    description: str = Field(..., description="Field description")
    data_type: str = Field(..., description="Expected data type")
    validation_rules: Optional[List[str]] = Field(default_factory=list, description="Validation rules")


class DerivedFieldSpec(BaseModel):
    """Specification for a derived field calculation."""
    description: str = Field(..., description="Field description")
    calculation: str = Field(..., description="Calculation expression (e.g., 'weight / (height ** 2)')")
    source_fields: List[str] = Field(..., description="Required source fields for calculation")
    data_type: str = Field(..., description="Expected result data type")


class DesiredOutputSchema(BaseModel):
    """Schema defining required and optional output fields."""
    required_fields: Dict[str, FieldSpec] = Field(..., description="Required output fields")
    optional_fields: Dict[str, FieldSpec] = Field(default_factory=dict, description="Optional output fields")
    derived_fields: Dict[str, DerivedFieldSpec] = Field(default_factory=dict, description="Derived field calculations")


class SimpleExtractionRequest(BaseModel):
    """Simple extraction request with minimal parameters and enhanced tracking."""
    extraction_intent: str = Field(..., description="Type of extraction (persona, knowledge_graph, financial, etc.)")
    desired_output: DesiredOutputSchema = Field(..., description="Schema defining required and optional output fields")
    user_id: Optional[str] = Field(None, description="Optional user identifier for data isolation")
    sector: Optional[str] = Field(None, description="Optional sector for validation and filtering")
    
    # Enhanced tracking identifiers
    session_id: Optional[str] = Field(None, description="Session tracking for user interactions")
    source_type: Optional[str] = Field(None, description="Source system type (web, mobile, api, etc.)")
    event_id: Optional[str] = Field(None, description="Specific event or transaction identifier")
    datetime_utc: Optional[datetime] = Field(None, description="Request timestamp")
    org_id: Optional[str] = Field(None, description="Organization identifier for multi-tenant systems")
    
    @field_validator('extraction_intent')
    @classmethod
    def validate_extraction_intent(cls, v):
        """Validate extraction intent values."""
        allowed_intents = ['persona', 'knowledge_graph', 'financial', 'document_rag', 'custom']
        if v not in allowed_intents:
            raise ValueError(f"Invalid extraction intent: {v}. Allowed values: {allowed_intents}")
        return v
    
    @field_validator('sector')
    @classmethod
    def validate_sector(cls, v):
        """Validate sector values."""
        if v is None:
            return v
        allowed_sectors = ['banking', 'healthcare', 'finance', 'education', 'retail', 'technology', 'general']
        if v not in allowed_sectors:
            raise ValueError(f"Invalid sector: {v}. Allowed values: {allowed_sectors}")
        return v


class QualityRequirements(BaseModel):
    """Quality requirements for extraction processing."""
    required_fields: List[str] = Field(..., description="List of required field names")
    optional_fields: List[str] = Field(default_factory=list, description="List of optional field names")
    minimum_score: float = Field(default=0.8, ge=0.0, le=1.0, description="Minimum quality threshold")
    max_retry_attempts: int = Field(default=3, ge=1, le=10, description="Maximum re-processing attempts")


class ProcessingContext(BaseModel):
    """Enhanced processing context with tracking identifiers."""
    request_id: str = Field(..., description="Unique request identifier")
    extraction_intent: str = Field(..., description="Type of extraction to perform")
    desired_output: DesiredOutputSchema = Field(..., description="Schema defining required and optional output fields")
    user_id: Optional[str] = Field(None, description="User identifier for data isolation")
    sector: Optional[str] = Field(None, description="Sector for validation and filtering")
    processing_mode: ProcessingMode = Field(..., description="Selected processing mode")
    quality_requirements: QualityRequirements = Field(..., description="Quality evaluation requirements")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Context creation timestamp")
    
    # Enhanced tracking context
    session_id: Optional[str] = Field(None, description="Session tracking identifier")
    source_type: Optional[str] = Field(None, description="Source system type")
    event_id: Optional[str] = Field(None, description="Event or transaction identifier")
    datetime_utc: Optional[datetime] = Field(None, description="Original request timestamp")
    org_id: Optional[str] = Field(None, description="Organization identifier")


class ProcessingResult(BaseModel):
    """Processing result with enhanced tracking and quality information."""
    request_id: str = Field(..., description="Request identifier")
    status: str = Field(..., description="Processing status (processing, intermediate, complete, failed)")
    data: Dict[str, Any] = Field(..., description="Extracted or intermediate data")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score for the result")
    is_final: bool = Field(..., description="Whether this is the final result")
    processing_mode: ProcessingMode = Field(..., description="Processing mode used")
    user_id: Optional[str] = Field(None, description="User identifier if applicable")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Result timestamp")
    feedback: Optional[str] = Field(None, description="Feedback for quality improvement")
    
    # Enhanced tracking in results
    session_id: Optional[str] = Field(None, description="Session tracking identifier")
    source_type: Optional[str] = Field(None, description="Source system type")
    event_id: Optional[str] = Field(None, description="Event or transaction identifier")
    datetime_utc: Optional[datetime] = Field(None, description="Original request timestamp")
    org_id: Optional[str] = Field(None, description="Organization identifier")
    
    # Additional quality and processing information
    execution_time: Optional[float] = Field(None, ge=0.0, description="Processing time in seconds")
    sources_used: List[str] = Field(default_factory=list, description="Data sources used in processing")
    missing_required_fields: List[str] = Field(default_factory=list, description="Missing required fields")
    populated_optional_fields: List[str] = Field(default_factory=list, description="Successfully populated optional fields")
    retry_attempt: int = Field(default=1, ge=1, description="Current retry attempt number")
    estimated_completion_time: Optional[datetime] = Field(None, description="Estimated completion time for intermediate results")