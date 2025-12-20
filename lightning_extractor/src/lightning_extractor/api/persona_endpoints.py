"""
Persona Extraction API endpoints using the new User Data Isolation system.

This module provides FastAPI endpoints specifically for persona extraction
with the SimpleRequestHandler and FlexibleDataLoader.
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional, List
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..core import (
    SimpleRequestHandler,
    FlexibleDataLoader,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    ProcessingResult
)

logger = logging.getLogger(__name__)

# Create router for persona endpoints
router = APIRouter(prefix="/api/v1/persona", tags=["persona"])

# Global handlers (initialized on startup)
request_handler: Optional[SimpleRequestHandler] = None
data_loader: Optional[FlexibleDataLoader] = None


def initialize_persona_handlers(
    base_data_path: str = "raw_input",
    client_id: str = "api_client",
    resource_id: str = "persona_extraction"
):
    """Initialize the persona extraction handlers."""
    global request_handler, data_loader
    
    request_handler = SimpleRequestHandler(
        base_data_path=base_data_path,
        client_id=client_id,
        resource_id=resource_id
    )
    
    data_loader = FlexibleDataLoader(
        base_data_path=base_data_path,
        client_id=client_id,
        resource_id=resource_id
    )
    
    logger.info(f"Persona handlers initialized with path: {base_data_path}/{client_id}/{resource_id}")


# Request/Response Models
class PersonaExtractionRequest(BaseModel):
    """Request model for persona extraction."""
    extraction_intent: str = "persona"
    user_id: Optional[str] = None
    sector: Optional[str] = None
    session_id: Optional[str] = None
    
    # Define what persona fields to extract
    required_fields: List[str] = [
        "name", "age", "user_persona", "user_context"
    ]
    optional_fields: List[str] = [
        "email", "occupation", "location", "key_interests", "financial_profile"
    ]
    
    # Custom fields (optional)
    custom_required_fields: Optional[dict] = None
    custom_optional_fields: Optional[dict] = None
    custom_derived_fields: Optional[dict] = None


class PersonaExtractionResponse(BaseModel):
    """Response model for persona extraction."""
    success: bool
    message: str
    request_id: str
    processing_mode: str
    data_available: bool
    file_count: int
    stream_url: str


class FileUploadResponse(BaseModel):
    """Response model for file upload."""
    success: bool
    message: str
    uploaded_files: List[str]
    file_count: int
    data_path: str


@router.post("/upload", response_model=FileUploadResponse)
async def upload_persona_data(
    files: List[UploadFile] = File(...),
    user_id: Optional[str] = Form(None),
    sector: Optional[str] = Form("general"),
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """
    Upload data files for persona extraction.
    
    Supports user-isolated uploads (with user_id) or general uploads.
    """
    if not data_loader:
        raise HTTPException(status_code=503, detail="Persona service not initialized")
    
    try:
        # Determine upload path
        if user_id:
            upload_path = await data_loader.create_data_structure(user_id)
            mode = "user_isolated"
        else:
            upload_path = await data_loader.create_data_structure()
            mode = "general"
        
        uploaded_files = []
        
        # Save uploaded files
        for file in files:
            if not file.filename:
                continue
                
            # Add sector prefix to filename if specified
            if sector and sector != "general":
                filename = f"{sector}_{file.filename}"
            else:
                filename = file.filename
            
            file_path = upload_path / filename
            
            # Save file
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)
            
            uploaded_files.append(filename)
            logger.info(f"Uploaded file: {filename} to {upload_path}")
        
        return FileUploadResponse(
            success=True,
            message=f"Successfully uploaded {len(uploaded_files)} files for {mode} processing",
            uploaded_files=uploaded_files,
            file_count=len(uploaded_files),
            data_path=str(upload_path)
        )
        
    except Exception as e:
        logger.error(f"File upload error: {e}")
        raise HTTPException(status_code=500, detail=f"File upload failed: {str(e)}")


@router.post("/extract", response_model=PersonaExtractionResponse)
async def create_persona_extraction(request: PersonaExtractionRequest):
    """
    Create a persona extraction request.
    
    Returns immediately with request info and streaming URL.
    """
    if not request_handler or not data_loader:
        raise HTTPException(status_code=503, detail="Persona service not initialized")
    
    try:
        # Create desired output schema
        desired_output = _create_persona_schema(request)
        
        # Create simple extraction request
        extraction_request = SimpleExtractionRequest(
            extraction_intent=request.extraction_intent,
            desired_output=desired_output,
            user_id=request.user_id,
            sector=request.sector,
            session_id=request.session_id,
            source_type="api",
            datetime_utc=datetime.utcnow()
        )
        
        # Check data availability
        mode_selector = request_handler.mode_selector
        selected_mode = mode_selector.select_mode(extraction_request)
        context = mode_selector.create_processing_context(extraction_request, selected_mode)
        
        validation = await data_loader.validate_data_availability(context)
        
        return PersonaExtractionResponse(
            success=True,
            message="Persona extraction request created",
            request_id=context.request_id,
            processing_mode=selected_mode.value,
            data_available=validation["data_available"],
            file_count=validation["file_count"],
            stream_url=f"/api/v1/persona/stream/{context.request_id}"
        )
        
    except Exception as e:
        logger.error(f"Persona extraction request error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create extraction request: {str(e)}")


@router.get("/stream/{request_id}")
async def stream_persona_extraction(request_id: str):
    """
    Stream persona extraction results using Server-Sent Events.
    
    Provides real-time updates as extraction progresses.
    """
    if not request_handler:
        raise HTTPException(status_code=503, detail="Persona service not initialized")
    
    try:
        # For demo purposes, we'll recreate the request from the request_id
        # In production, you'd store the original request
        
        # Determine if this is a user-specific or general request based on request_id pattern
        is_user_request = "user_" in request_id.lower()
        user_id = "user_12345" if is_user_request else None
        
        # Create a sample request for streaming
        desired_output = _create_default_persona_schema()
        
        extraction_request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id=user_id,
            sector="banking",
            session_id=request_id,
            source_type="api_stream"
        )
        
        async def sse_generator():
            """Generate Server-Sent Events for persona extraction."""
            try:
                async for result in request_handler.process_request(extraction_request):
                    # Format as SSE
                    event_data = {
                        "request_id": result.request_id,
                        "status": result.status,
                        "data": result.data,
                        "quality_score": result.quality_score,
                        "is_final": result.is_final,
                        "processing_mode": result.processing_mode.value,
                        "timestamp": result.timestamp.isoformat(),
                        "execution_time": result.execution_time,
                        "sources_used": result.sources_used
                    }
                    
                    # Send as SSE event
                    yield f"data: {event_data}\n\n"
                    
                    if result.is_final:
                        yield f"event: complete\ndata: {{'message': 'Extraction completed'}}\n\n"
                        break
                        
            except Exception as e:
                error_data = {
                    "error": str(e),
                    "request_id": request_id,
                    "status": "error"
                }
                yield f"event: error\ndata: {error_data}\n\n"
        
        return StreamingResponse(
            sse_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "Cache-Control"
            }
        )
        
    except Exception as e:
        logger.error(f"Streaming error for request {request_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to start streaming: {str(e)}")


@router.get("/data/info")
async def get_data_info(user_id: Optional[str] = None):
    """Get information about available data for persona extraction."""
    if not data_loader:
        raise HTTPException(status_code=503, detail="Persona service not initialized")
    
    try:
        # Get data path information
        path_info = data_loader.get_data_path_info(user_id)
        
        # If path exists, get file information
        files_info = []
        if path_info["exists"]:
            data_path = Path(path_info["path"])
            if user_id:
                files = await data_loader.file_organizer.discover_files(data_path)
            else:
                files = await data_loader.file_organizer.discover_all_files(data_path)
            
            files_info = [
                {
                    "name": f.name,
                    "type": f.type,
                    "size": f.size,
                    "sector_hint": f.sector_hint
                }
                for f in files
            ]
        
        return {
            "success": True,
            "path_info": path_info,
            "files": files_info,
            "file_count": len(files_info)
        }
        
    except Exception as e:
        logger.error(f"Data info error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get data info: {str(e)}")


@router.get("/health")
async def persona_health_check():
    """Health check for persona extraction service."""
    return {
        "success": True,
        "message": "Persona extraction service is healthy",
        "handlers_initialized": request_handler is not None and data_loader is not None,
        "timestamp": datetime.utcnow().isoformat()
    }


def _create_persona_schema(request: PersonaExtractionRequest) -> DesiredOutputSchema:
    """Create desired output schema from request."""
    
    # Use custom fields if provided, otherwise use defaults
    if request.custom_required_fields:
        required_fields = {
            name: FieldSpec(description=spec.get("description", ""), data_type=spec.get("data_type", "string"))
            for name, spec in request.custom_required_fields.items()
        }
    else:
        required_fields = {
            field: FieldSpec(description=f"Extracted {field}", data_type="string")
            for field in request.required_fields
        }
    
    if request.custom_optional_fields:
        optional_fields = {
            name: FieldSpec(description=spec.get("description", ""), data_type=spec.get("data_type", "string"))
            for name, spec in request.custom_optional_fields.items()
        }
    else:
        optional_fields = {
            field: FieldSpec(description=f"Optional {field}", data_type="string")
            for field in request.optional_fields
        }
    
    # Add derived fields if provided
    derived_fields = {}
    if request.custom_derived_fields:
        derived_fields = {
            name: DerivedFieldSpec(
                description=spec.get("description", ""),
                calculation=spec.get("calculation", ""),
                source_fields=spec.get("source_fields", []),
                data_type=spec.get("data_type", "string")
            )
            for name, spec in request.custom_derived_fields.items()
        }
    else:
        # Add default derived fields
        if "age" in required_fields:
            derived_fields["age_category"] = DerivedFieldSpec(
                description="Age category classification",
                calculation="'young_adult' if age < 30 else 'adult' if age < 50 else 'senior'",
                source_fields=["age"],
                data_type="string"
            )
    
    return DesiredOutputSchema(
        required_fields=required_fields,
        optional_fields=optional_fields,
        derived_fields=derived_fields
    )


def _create_default_persona_schema() -> DesiredOutputSchema:
    """Create default persona extraction schema."""
    return DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="Person's full name", data_type="string"),
            "age": FieldSpec(description="Person's age in years", data_type="integer"),
            "user_persona": FieldSpec(description="User persona classification", data_type="string"),
            "user_context": FieldSpec(description="User context summary", data_type="string")
        },
        optional_fields={
            "email": FieldSpec(description="Email address", data_type="string"),
            "occupation": FieldSpec(description="Job title or occupation", data_type="string"),
            "location": FieldSpec(description="Geographic location", data_type="string"),
            "key_interests": FieldSpec(description="Key interests and hobbies", data_type="list"),
            "financial_profile": FieldSpec(description="Financial profile summary", data_type="string")
        },
        derived_fields={
            "age_category": DerivedFieldSpec(
                description="Age category classification",
                calculation="'young_adult' if age < 30 else 'adult' if age < 50 else 'senior'",
                source_fields=["age"],
                data_type="string"
            )
        }
    )