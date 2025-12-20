"""
Simple Persona Extraction Service API

A simple backend API that processes raw data files in a single request,
automatically handling user data isolation through the existing lightning extractor system.

Requirements: 1.1, 2.4
"""

import time
import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# Import the PersonaExtractionService
from persona_extraction_service import PersonaExtractionService


# API Models
class ExtractionRequest(BaseModel):
    """Simple extraction request model."""
    user_id: str = Field(..., description="Unique user identifier")
    event_id: str = Field(..., description="Unique event identifier")
    client_id: Optional[str] = Field("default_client", description="Client identifier")
    resource_id: Optional[str] = Field("persona_extraction", description="Resource identifier")
    
    # Raw data (one of these will be provided)
    raw_data: Optional[str] = Field(None, description="JSON string data")
    
    # Simple parameters
    parameters: Optional[Dict[str, Any]] = Field(None, description="Extraction parameters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "user_12345",
                "event_id": "event_abc123",
                "client_id": "demo_client",
                "resource_id": "demo_resource",
                "raw_data": '{"name": "John Doe", "age": 35, "income": 75000}',
                "parameters": {
                    "persona": ["demographics", "preferences", "behaviors"],
                    "context": ["goals", "pain_points", "motivations"],
                    "detail_level": "comprehensive",
                    "include_metadata": True
                }
            }
        }


class ExtractionResponse(BaseModel):
    """Simple extraction response model."""
    success: bool = Field(..., description="Whether the extraction was successful")
    event_id: str = Field(..., description="Event identifier")
    user_id: str = Field(..., description="User identifier")
    
    # Extracted data
    persona: Optional[Dict[str, Any]] = Field(None, description="Extracted persona data")
    context: Optional[Dict[str, Any]] = Field(None, description="Extracted context data")
    
    # Basic metadata
    metadata: Optional[Dict[str, Any]] = Field(None, description="Processing metadata")
    
    # Error info if failed
    error: Optional[str] = Field(None, description="Error message if failed")
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "event_id": "event_abc123",
                "user_id": "user_12345",
                "persona": {
                    "demographics": {
                        "age_group": "30-40",
                        "income_bracket": "Upper Middle ($70K-$100K)"
                    },
                    "preferences": {
                        "communication_style": "Digital",
                        "service_preferences": ["Self-service", "Mobile"]
                    }
                },
                "context": {
                    "goals": ["Financial Security", "Career Growth"],
                    "pain_points": ["Time Constraints", "Complex Processes"]
                },
                "metadata": {
                    "processing_time": 2.5,
                    "data_type": "json",
                    "records_processed": 1,
                    "user_directory": "raw_input/demo_client/demo_resource/user_12345"
                }
            }
        }


class HealthResponse(BaseModel):
    """Health check response model."""
    status: str = Field(..., description="Service status")
    service: str = Field(..., description="Service name")
    version: str = Field(..., description="Service version")
    timestamp: float = Field(..., description="Current timestamp")
    uptime: float = Field(..., description="Service uptime in seconds")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "service": "persona-extraction-service",
                "version": "0.1.0",
                "timestamp": 1704110400.0,
                "uptime": 3600.0
            }
        }


# Application setup
app_start_time = time.time()

# Initialize the PersonaExtractionService
extraction_service = PersonaExtractionService(
    base_path="raw_input",
    client_id="default_client", 
    resource_id="persona_extraction"
)

app = FastAPI(
    title="Persona Extraction Service",
    description="Simple API service for extracting persona information from raw data",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS for cross-origin access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """Handle HTTP exceptions with structured responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "status_code": exc.status_code,
            "timestamp": time.time()
        },
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc: Exception):
    """Handle unexpected exceptions."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "timestamp": time.time()
        },
    )


# API Endpoints

@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint.
    
    Returns service health status and basic system information.
    
    Returns:
        HealthResponse: Health status information
    
    Requirements: 2.4
    """
    uptime = time.time() - app_start_time
    
    return HealthResponse(
        status="healthy",
        service="persona-extraction-service",
        version="0.1.0",
        timestamp=time.time(),
        uptime=uptime
    )


@app.post("/api/extract", response_model=ExtractionResponse, tags=["Extraction"])
async def extract_persona(
    user_id: str = Form(..., description="Unique user identifier"),
    event_id: str = Form(..., description="Unique event identifier"),
    client_id: str = Form("default_client", description="Client identifier"),
    resource_id: str = Form("persona_extraction", description="Resource identifier"),
    raw_data: Optional[str] = Form(None, description="JSON string data"),
    file: Optional[UploadFile] = File(None, description="Uploaded file (CSV, PDF, JSON)"),
    parameters: Optional[str] = Form(None, description="JSON string of extraction parameters")
) -> ExtractionResponse:
    """
    Single extraction endpoint that processes raw data with user identification.
    
    Processes raw data files through a single API request, automatically handling 
    user data isolation and leveraging the existing lightning extractor system 
    for persona and context extraction.
    
    Enhanced with comprehensive request validation, file type detection, and 
    parameter parsing as required by task 3.
    
    Args:
        user_id: Unique user identifier
        event_id: Unique event identifier  
        client_id: Client identifier (defaults to "default_client")
        resource_id: Resource identifier (defaults to "persona_extraction")
        raw_data: JSON string data (optional)
        file: Uploaded file (CSV, PDF, JSON) (optional)
        parameters: JSON string of extraction parameters (optional)
    
    Returns:
        ExtractionResponse: Extracted persona and context information
    
    Raises:
        HTTPException: If request validation fails or processing cannot be completed
    
    Requirements: 1.1, 1.4, 2.1, 2.2, 2.4
    """
    start_time = time.time()
    
    try:
        # Validate that either raw_data or file is provided
        if not raw_data and not file:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Either raw_data or file must be provided"
            )
        
        # Parse and validate extraction parameters (Task 3 requirement)
        extraction_params = {}
        if parameters:
            try:
                extraction_params = json.loads(parameters)
                # Validate parameter structure
                if not isinstance(extraction_params, dict):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Parameters must be a JSON object"
                    )
            except json.JSONDecodeError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid JSON format in parameters: {str(e)}"
                )
        
        # Prepare file content if file is provided (Task 3 requirement - file type detection)
        file_content = None
        file_name = None
        if file:
            # Validate file size (basic security measure)
            max_file_size = 10 * 1024 * 1024  # 10MB limit
            file_content = await file.read()
            if len(file_content) > max_file_size:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="File size exceeds maximum limit of 10MB"
                )
            
            file_name = file.filename
            
            # Validate file type (Task 3 requirement)
            if file_name:
                allowed_extensions = {'.csv', '.json', '.pdf', '.txt', '.docx', '.md'}
                file_extension = Path(file_name).suffix.lower()
                if file_extension not in allowed_extensions:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported file type: {file_extension}. Allowed types: {', '.join(allowed_extensions)}"
                    )
        
        # Update the extraction service configuration if different client/resource provided
        if client_id != "default_client" or resource_id != "persona_extraction":
            # Create a new service instance with the specified client/resource
            service = PersonaExtractionService(
                base_path="raw_input",
                client_id=client_id,
                resource_id=resource_id
            )
        else:
            service = extraction_service
        
        # Process the extraction request using the PersonaExtractionService
        # This now includes comprehensive validation and parameter parsing
        result = await service.process_extraction_request(
            user_id=user_id,
            event_id=event_id,
            raw_data=raw_data,
            file_content=file_content,
            file_name=file_name,
            parameters=extraction_params
        )
        
        # Check if processing was successful
        if not result.get("success", False):
            # Determine appropriate HTTP status code based on error type
            error_message = result.get("error", "Processing failed")
            if "validation failed" in error_message.lower():
                status_code = status.HTTP_400_BAD_REQUEST
            else:
                status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
            
            raise HTTPException(
                status_code=status_code,
                detail=error_message
            )
        
        return ExtractionResponse(
            success=result["success"],
            event_id=result["event_id"],
            user_id=result["user_id"],
            persona=result.get("persona"),
            context=result.get("context"),
            metadata=result.get("metadata"),
            error=result.get("error")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in extract_persona endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process extraction request: {str(e)}"
        )


def run_server():
    """Run the FastAPI server."""
    uvicorn.run(
        "persona_extraction_api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )


if __name__ == "__main__":
    run_server()