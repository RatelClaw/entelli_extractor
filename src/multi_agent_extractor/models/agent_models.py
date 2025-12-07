"""
Internal data models for agent communication and workflow management.

These models are used for inter-agent communication via Redis and workflow state management.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum
import json


class PipelineType(str, Enum):
    """Types of processing pipelines."""
    STRUCTURED = "structured"
    UNSTRUCTURED = "unstructured"


class ExecutionPlan(BaseModel):
    """
    Execution plan created by the orchestrator for coordinating agents.
    
    Requirements: 2.3, 2.4
    """
    request_id: str = Field(
        ...,
        description="Unique identifier for the request"
    )
    intent: Dict[str, Any] = Field(
        ...,
        description="Parsed intent analysis including objectives and data requirements"
    )
    pipelines: List[PipelineType] = Field(
        ...,
        description="List of pipelines to execute (structured, unstructured, or both)"
    )
    dependencies: Dict[str, List[str]] = Field(
        default={},
        description="Task dependency graph mapping task IDs to their dependencies"
    )
    stages: List[Dict[str, Any]] = Field(
        default=[],
        description="Ordered stages of execution with agent assignments"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "ExecutionPlan":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class ProposedSchema(BaseModel):
    """
    Schema proposal from the Schema Proposal Agent.
    
    Requirements: 2.3
    """
    fields: Dict[str, Any] = Field(
        ...,
        description="Unified schema fields with types and metadata"
    )
    source_mappings: Dict[str, List[str]] = Field(
        ...,
        description="Mapping of output fields to source file columns/fields"
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for the proposed schema"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "ProposedSchema":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class DocumentType(str, Enum):
    """Types of documents that can be processed."""
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    UNKNOWN = "unknown"


class Document(BaseModel):
    """
    Representation of a document for unstructured data processing.
    
    Requirements: 2.4
    """
    path: str = Field(
        ...,
        description="File path to the document"
    )
    content: str = Field(
        ...,
        description="Extracted text content from the document"
    )
    doc_type: DocumentType = Field(
        ...,
        description="Type of document (PDF, DOCX, etc.)"
    )
    relevance_score: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Relevance score to user intent"
    )
    metadata: Dict[str, Any] = Field(
        default={},
        description="Additional metadata (page count, author, etc.)"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "Document":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class Entity(BaseModel):
    """
    Named entity extracted from unstructured text.
    
    Requirements: 2.4
    """
    text: str = Field(
        ...,
        description="The entity text"
    )
    label: str = Field(
        ...,
        description="Entity type label (PERSON, ORG, DATE, etc.)"
    )
    start: int = Field(
        ...,
        ge=0,
        description="Start position in the source text"
    )
    end: int = Field(
        ...,
        ge=0,
        description="End position in the source text"
    )
    confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Confidence score for the entity extraction"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "Entity":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class ExtractionMethod(str, Enum):
    """Methods used for data extraction."""
    DIRECT_ENTITY_MATCH = "direct_entity_match"
    SEMANTIC_SEARCH = "semantic_search"
    CHAIN_OF_THOUGHT = "chain_of_thought"
    STRUCTURED_QUERY = "structured_query"
    FUZZY_MATCH = "fuzzy_match"


class ExtractionStrategy(BaseModel):
    """
    Strategy for extracting data from documents.
    
    Requirements: 2.4
    """
    methods: List[ExtractionMethod] = Field(
        ...,
        description="Ordered list of extraction methods to try"
    )
    priority: List[str] = Field(
        ...,
        description="Priority order for document processing"
    )
    parameters: Dict[str, Any] = Field(
        default={},
        description="Method-specific parameters (thresholds, limits, etc.)"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "ExtractionStrategy":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class ValidationResult(BaseModel):
    """
    Result of output validation and quality assurance.
    
    Requirements: 7.1
    """
    is_complete: bool = Field(
        ...,
        description="Whether all required fields are populated"
    )
    missing_required_fields: List[str] = Field(
        default=[],
        description="List of required fields that are missing or incomplete"
    )
    populated_optional_fields: List[str] = Field(
        default=[],
        description="List of optional fields that were successfully populated"
    )
    quality_issues: List[str] = Field(
        default=[],
        description="List of quality issues detected (low confidence, inconsistencies, etc.)"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "ValidationResult":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class SynthesizedOutput(BaseModel):
    """
    Final synthesized output from the Output Synthesis & QA Agent.
    
    Requirements: 7.1
    """
    data: Dict[str, Any] = Field(
        ...,
        description="Merged and validated output data"
    )
    confidence: Dict[str, float] = Field(
        default={},
        description="Confidence scores for each output field"
    )
    validation: ValidationResult = Field(
        ...,
        description="Validation results for the output"
    )
    requires_feedback: bool = Field(
        default=False,
        description="Whether feedback loop should be triggered"
    )
    feedback: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Feedback for re-extraction if required"
    )
    sources: Dict[str, List[str]] = Field(
        default={},
        description="Source files/methods used for each field"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "SynthesizedOutput":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)


class DocumentAnalysis(BaseModel):
    """
    Analysis results from the Unstructured Intent & File Analysis Agent.
    
    Requirements: 2.4
    """
    documents: List[Document] = Field(
        ...,
        description="Analyzed and ranked documents"
    )
    strategy: ExtractionStrategy = Field(
        ...,
        description="Determined extraction strategy"
    )
    
    def to_redis_message(self) -> str:
        """Serialize to JSON string for Redis message passing."""
        return self.model_dump_json()
    
    @classmethod
    def from_redis_message(cls, message: str) -> "DocumentAnalysis":
        """Deserialize from Redis message JSON string."""
        return cls.model_validate_json(message)
