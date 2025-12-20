"""
API-specific models and schemas for FastAPI endpoints.

Extends core models with API-specific validation and response formatting.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field

from ..core.models import (
    ExtractionRequest,
    ExtractionResult,
    ValidationResult,
    FieldResult,
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements,
    SimpleExtractionRequest,
    ProcessingContext,
    ProcessingResult,
    ProcessingMode,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    QualityRequirements
)


class APIResponse(BaseModel):
    """Base API response model."""
    success: bool = Field(..., description="Whether the request was successful")
    message: str = Field(..., description="Response message")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Response timestamp")


class ExtractionRequestAPI(ExtractionRequest):
    """API version of extraction request with additional validation."""
    
    class Config:
        """Pydantic configuration for API model."""
        json_schema_extra = {
            "example": {
                "extraction_intent": "persona",
                "target_sector": "finance",
                "extraction_instructions": "Extract demographic and behavioral data for customer personas",
                "desired_output_schema": {
                    "age": "integer",
                    "income": "float",
                    "preferences": "array"
                },
                "data_sources": {
                    "structured_sources": [
                        {
                            "source_id": "customer_data",
                            "source_type": "csv",
                            "file_path": "/data/customers.csv"
                        }
                    ],
                    "unstructured_sources": [
                        {
                            "source_id": "survey_responses",
                            "source_type": "pdf",
                            "file_path": "/data/survey.pdf"
                        }
                    ]
                },
                "streaming_enabled": True
            }
        }


class ExtractionResponseAPI(APIResponse):
    """API response for extraction requests."""
    request_id: str = Field(..., description="Unique request identifier")
    status: str = Field(..., description="Current extraction status")
    data: Optional[Dict[str, Any]] = Field(None, description="Extracted data (if available)")
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Extraction started successfully",
                "timestamp": "2024-01-01T12:00:00Z",
                "request_id": "1704110400000-abc12345",
                "status": "processing",
                "data": None
            }
        }


class StatusResponseAPI(APIResponse):
    """API response for status requests."""
    request_id: str = Field(..., description="Request identifier")
    status: str = Field(..., description="Current status")
    progress: float = Field(..., ge=0.0, le=1.0, description="Progress percentage (0.0 to 1.0)")
    execution_time: float = Field(..., ge=0.0, description="Execution time in seconds")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")
    current_data: Optional[Dict[str, Any]] = Field(None, description="Current partial data")
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Request is processing",
                "timestamp": "2024-01-01T12:00:30Z",
                "request_id": "1704110400000-abc12345",
                "status": "processing",
                "progress": 0.65,
                "execution_time": 30.5,
                "estimated_completion": "2024-01-01T12:01:00Z",
                "current_data": {
                    "age": 35,
                    "income": 75000.0
                }
            }
        }


class StreamingEventAPI(BaseModel):
    """Model for Server-Sent Events streaming."""
    event: str = Field(..., description="Event type")
    data: Dict[str, Any] = Field(..., description="Event data")
    id: Optional[str] = Field(None, description="Event ID")
    retry: Optional[int] = Field(None, description="Retry interval in milliseconds")
    
    def to_sse_format(self) -> str:
        """Convert to Server-Sent Events format."""
        lines = []
        
        if self.id:
            lines.append(f"id: {self.id}")
        
        if self.retry:
            lines.append(f"retry: {self.retry}")
        
        lines.append(f"event: {self.event}")
        
        # Handle multi-line data
        import json
        data_str = json.dumps(self.data)
        for line in data_str.split('\n'):
            lines.append(f"data: {line}")
        
        lines.append("")  # Empty line to end event
        return "\n".join(lines)


class WebSocketMessage(BaseModel):
    """Model for WebSocket messages."""
    type: str = Field(..., description="Message type")
    request_id: str = Field(..., description="Request identifier")
    data: Dict[str, Any] = Field(..., description="Message data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")


class ErrorResponseAPI(APIResponse):
    """API response for errors."""
    error_code: str = Field(..., description="Error code")
    error_details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    
    def __init__(self, message: str, error_code: str = "INTERNAL_ERROR", **kwargs):
        super().__init__(
            success=False,
            message=message,
            error_code=error_code,
            **kwargs
        )
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": False,
                "message": "Invalid extraction intent provided",
                "timestamp": "2024-01-01T12:00:00Z",
                "error_code": "VALIDATION_ERROR",
                "error_details": {
                    "field": "extraction_intent",
                    "allowed_values": ["persona", "knowledge_graph", "financial_analysis"]
                }
            }
        }


class HealthCheckResponse(APIResponse):
    """Health check response model."""
    version: str = Field(..., description="Application version")
    environment: str = Field(..., description="Environment name")
    uptime: float = Field(..., description="Uptime in seconds")
    dependencies: Dict[str, str] = Field(..., description="Dependency status")
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Service is healthy",
                "timestamp": "2024-01-01T12:00:00Z",
                "version": "0.1.0",
                "environment": "development",
                "uptime": 3600.0,
                "dependencies": {
                    "redis": "connected",
                    "openrouter": "connected",
                    "vector_store": "connected"
                }
            }
        }


class SimpleExtractionRequestAPI(SimpleExtractionRequest):
    """API version of SimpleExtractionRequest with additional validation and examples."""
    
    class Config:
        """Pydantic configuration for API model."""
        json_schema_extra = {
            "example": {
                "extraction_intent": "persona",
                "desired_output": {
                    "required_fields": {
                        "name": {
                            "description": "User's full name",
                            "data_type": "string"
                        },
                        "user_persona": {
                            "description": "User persona classification",
                            "data_type": "string"
                        },
                        "user_context": {
                            "description": "User context and background",
                            "data_type": "string"
                        },
                        "user_income_usd": {
                            "description": "User's annual income in USD",
                            "data_type": "float"
                        }
                    },
                    "optional_fields": {
                        "occupation": {
                            "description": "User's occupation",
                            "data_type": "string"
                        },
                        "marital_status": {
                            "description": "User's marital status",
                            "data_type": "string"
                        },
                        "gender": {
                            "description": "User's gender",
                            "data_type": "string"
                        },
                        "key_interests": {
                            "description": "User's key interests and hobbies",
                            "data_type": "array"
                        }
                    },
                    "derived_fields": {
                        "bmi": {
                            "description": "Body Mass Index calculated from height and weight",
                            "calculation": "weight / (height ** 2)",
                            "source_fields": ["weight", "height"],
                            "data_type": "float"
                        }
                    }
                },
                "user_id": "user_12345",
                "sector": "banking",
                "session_id": "session_abc123",
                "source_type": "web",
                "event_id": "event_xyz789",
                "datetime_utc": "2024-01-01T12:00:00Z",
                "org_id": "org_456"
            }
        }


class ProcessingResultAPI(APIResponse):
    """API response for processing results with enhanced tracking."""
    request_id: str = Field(..., description="Request identifier")
    status: str = Field(..., description="Processing status")
    data: Dict[str, Any] = Field(..., description="Extracted or intermediate data")
    quality_score: float = Field(..., ge=0.0, le=1.0, description="Quality score")
    is_final: bool = Field(..., description="Whether this is the final result")
    processing_mode: ProcessingMode = Field(..., description="Processing mode used")
    user_id: Optional[str] = Field(None, description="User identifier if applicable")
    feedback: Optional[str] = Field(None, description="Quality improvement feedback")
    
    # Enhanced tracking
    session_id: Optional[str] = Field(None, description="Session tracking identifier")
    source_type: Optional[str] = Field(None, description="Source system type")
    event_id: Optional[str] = Field(None, description="Event identifier")
    datetime_utc: Optional[datetime] = Field(None, description="Original request timestamp")
    org_id: Optional[str] = Field(None, description="Organization identifier")
    
    # Processing details
    execution_time: Optional[float] = Field(None, description="Processing time in seconds")
    sources_used: List[str] = Field(default_factory=list, description="Data sources used")
    missing_required_fields: List[str] = Field(default_factory=list, description="Missing required fields")
    populated_optional_fields: List[str] = Field(default_factory=list, description="Populated optional fields")
    retry_attempt: int = Field(default=1, description="Current retry attempt")
    estimated_completion_time: Optional[datetime] = Field(None, description="Estimated completion time")
    
    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Processing completed successfully",
                "timestamp": "2024-01-01T12:01:00Z",
                "request_id": "req_12345",
                "status": "complete",
                "data": {
                    "name": "John Doe",
                    "user_persona": "Tech-savvy Professional",
                    "user_context": "Software engineer with high income",
                    "user_income_usd": 95000.0,
                    "occupation": "Software Engineer",
                    "bmi": 23.5
                },
                "quality_score": 0.95,
                "is_final": True,
                "processing_mode": "user_isolated",
                "user_id": "user_12345",
                "session_id": "session_abc123",
                "source_type": "web",
                "event_id": "event_xyz789",
                "datetime_utc": "2024-01-01T12:00:00Z",
                "org_id": "org_456",
                "execution_time": 8.5,
                "sources_used": ["user_data.csv", "preferences.json"],
                "missing_required_fields": [],
                "populated_optional_fields": ["occupation"],
                "retry_attempt": 1
            }
        }