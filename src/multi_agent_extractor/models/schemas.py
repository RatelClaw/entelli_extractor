"""
Request and Response schemas for the Multi-Agent Data Extractor API.

This module defines the Pydantic models for API request validation and response formatting.
"""

from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class RequestSchema(BaseModel):
    """
    Schema for extraction requests submitted to the API.
    
    Validates all input fields including file paths, intent, and output schemas.
    Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
    """
    request_id: str = Field(
        ...,
        description="Unique identifier for the request",
        min_length=1
    )
    user_intent: str = Field(
        ...,
        description="Natural language description of the extraction goal",
        min_length=1
    )
    structured_input_file_paths_json: Optional[List[str]] = Field(
        default=[],
        description="List of JSON file paths to process"
    )
    structured_input_file_paths_csv: Optional[List[str]] = Field(
        default=[],
        description="List of CSV file paths to process"
    )
    unstructured_input_file_paths: Optional[List[str]] = Field(
        default=[],
        description="List of unstructured file paths (PDF, DOCX) to process"
    )
    additional_markdown_instructions: Optional[str] = Field(
        default=None,
        description="Additional instructions in markdown format"
    )
    desired_output_schema: Dict[str, Any] = Field(
        ...,
        description="Required output schema defining the structure of extracted data"
    )
    optional_output_schema: Optional[Dict[str, Any]] = Field(
        default={},
        description="Optional fields to extract if available"
    )
    previous_output_data: Optional[Dict[str, Any]] = Field(
        default={},
        description="Previous extraction results for stateful processing"
    )
    
    @field_validator('request_id')
    @classmethod
    def validate_request_id(cls, v: str) -> str:
        """Validate request_id is not empty."""
        if not v or not v.strip():
            raise ValueError("request_id cannot be empty")
        return v.strip()
    
    @field_validator('user_intent')
    @classmethod
    def validate_user_intent(cls, v: str) -> str:
        """Validate user_intent is not empty."""
        if not v or not v.strip():
            raise ValueError("user_intent cannot be empty")
        return v.strip()
    
    @field_validator('desired_output_schema')
    @classmethod
    def validate_desired_output_schema(cls, v: Dict[str, Any]) -> Dict[str, Any]:
        """Validate desired_output_schema is not empty."""
        if not v:
            raise ValueError("desired_output_schema cannot be empty")
        return v
    
    @field_validator(
        'structured_input_file_paths_json',
        'structured_input_file_paths_csv',
        'unstructured_input_file_paths'
    )
    @classmethod
    def validate_file_paths(cls, v: Optional[List[str]]) -> List[str]:
        """Validate file paths are not empty strings."""
        if v is None:
            return []
        # Filter out empty strings and validate paths
        valid_paths = [path.strip() for path in v if path and path.strip()]
        return valid_paths
    
    def model_post_init(self, __context: Any) -> None:
        """Validate that at least one input source is provided."""
        has_input = (
            bool(self.structured_input_file_paths_json) or
            bool(self.structured_input_file_paths_csv) or
            bool(self.unstructured_input_file_paths)
        )
        if not has_input:
            raise ValueError(
                "At least one input source must be provided "
                "(structured_input_file_paths_json, structured_input_file_paths_csv, "
                "or unstructured_input_file_paths)"
            )


class ResponseStatus(str, Enum):
    """Status values for extraction responses."""
    SUCCESS = "success"
    PARTIAL = "partial"
    ERROR = "error"


class ResponseSchema(BaseModel):
    """
    Schema for extraction responses returned by the API.
    
    Contains extracted data, metadata, and any errors encountered.
    Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
    """
    request_id: str = Field(
        ...,
        description="Unique identifier matching the request"
    )
    status: ResponseStatus = Field(
        ...,
        description="Status of the extraction (success, partial, error)"
    )
    output_data: Dict[str, Any] = Field(
        default={},
        description="Extracted data conforming to the desired output schema"
    )
    metadata: Dict[str, Any] = Field(
        default={},
        description="Metadata about the extraction process (confidence scores, sources, etc.)"
    )
    errors: Optional[List[str]] = Field(
        default=[],
        description="List of errors encountered during extraction"
    )
    
    @field_validator('request_id')
    @classmethod
    def validate_request_id(cls, v: str) -> str:
        """Validate request_id is not empty."""
        if not v or not v.strip():
            raise ValueError("request_id cannot be empty")
        return v.strip()
    
    def model_post_init(self, __context: Any) -> None:
        """Validate response consistency."""
        # If status is success, there should be output_data
        if self.status == ResponseStatus.SUCCESS and not self.output_data:
            raise ValueError("SUCCESS status requires non-empty output_data")
        
        # If status is error, there should be errors
        if self.status == ResponseStatus.ERROR and not self.errors:
            raise ValueError("ERROR status requires non-empty errors list")
