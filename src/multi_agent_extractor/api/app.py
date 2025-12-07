"""
FastAPI application for the Multi-Agent Data Extractor API.

This module implements the API Gateway with request validation, routing,
and core endpoints for data extraction.

Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
"""

from fastapi import FastAPI, HTTPException, Request, status, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from typing import Dict, Any
import logging
import time

from ..models.schemas import RequestSchema, ResponseSchema, ResponseStatus
from ..config.settings import get_config
from .middleware import RateLimitMiddleware
from .state_manager import RequestStateManager
from .auth import verify_api_key, validate_request_security, SecurityValidator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI application."""
    # Startup
    logger.info("Starting Multi-Agent Data Extractor API")
    config = get_config()
    logger.info(f"Configuration loaded: LLM Provider={config.llm_provider}")
    
    # Initialize state manager
    app.state.state_manager = RequestStateManager()
    
    # Initialize orchestrator
    from ..orchestrator import MultiAgentOrchestrator
    logger.info("Initializing Multi-Agent Orchestrator")
    app.state.orchestrator = MultiAgentOrchestrator(
        redact_pii=False,  # Can be configured via environment
        max_feedback_iterations=3
    )
    logger.info("Orchestrator initialized successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Multi-Agent Data Extractor API")
    # Cleanup resources if needed


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    config = get_config()
    
    app = FastAPI(
        title="Multi-Agent Data Extractor API",
        description="Production-grade multi-agent system for data extraction and processing",
        version="0.1.0",
        lifespan=lifespan,
    )
    
    # Configure CORS
    if config.enable_cors:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],  # Configure appropriately for production
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    # Add rate limiting middleware
    app.add_middleware(RateLimitMiddleware)
    
    # Exception handlers
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTP exceptions with structured responses."""
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.detail,
                "status_code": exc.status_code,
            },
        )
    
    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected exceptions."""
        logger.error(f"Unexpected error: {exc}", exc_info=True)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "detail": str(exc) if config.log_level == "DEBUG" else "An unexpected error occurred",
            },
        )
    
    return app


# Create app instance
app = create_app()


@app.get("/api/v1/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns service health status and basic system information.
    
    Returns:
        Dict[str, Any]: Health status information
    
    Requirements: 1.1
    """
    config = get_config()
    
    return {
        "status": "healthy",
        "service": "multi-agent-data-extractor",
        "version": "0.1.0",
        "llm_provider": config.llm_provider,
        "timestamp": time.time(),
    }


async def _execute_pipeline_background(
    request_id: str,
    request: RequestSchema,
    orchestrator,
    state_manager
):
    """Execute the pipeline in the background and update state.
    
    Args:
        request_id: Request identifier
        request: Request schema
        orchestrator: Multi-agent orchestrator instance
        state_manager: Request state manager
    """
    try:
        # Update state to processing
        await state_manager.update_request_state(
            request_id,
            status="processing",
            metadata={"stage": "pipeline_execution", "timestamp": time.time()}
        )
        
        # Execute the pipeline
        logger.info(f"Starting pipeline execution for request {request_id}")
        response = await orchestrator.execute_request(request)
        
        # Update state with results
        final_status = "completed" if response.status == ResponseStatus.SUCCESS else "partial"
        await state_manager.update_request_state(
            request_id,
            status=final_status,
            output_data=response.output_data,
            metadata=response.metadata,
            errors=response.errors
        )
        
        logger.info(f"Pipeline execution completed for request {request_id} with status {final_status}")
        
    except Exception as e:
        logger.error(f"Pipeline execution failed for request {request_id}: {e}", exc_info=True)
        
        # Update state with error
        await state_manager.update_request_state(
            request_id,
            status="failed",
            errors=[str(e)],
            metadata={"error_type": type(e).__name__, "timestamp": time.time()}
        )


@app.post(
    "/api/v1/extract",
    response_model=ResponseSchema,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Extraction"],
)
async def create_extraction_request(
    request: RequestSchema,
    background_tasks: BackgroundTasks,
    api_key: str = Depends(verify_api_key),
) -> ResponseSchema:
    """
    Submit a data extraction request.
    
    This endpoint accepts extraction requests with structured and/or unstructured
    input files, processes them through the multi-agent system, and returns
    extracted data conforming to the desired output schema.
    
    The pipeline executes in the background. Use GET /api/v1/extract/{request_id}
    to check the status and retrieve results.
    
    Args:
        request: RequestSchema containing extraction parameters
        background_tasks: FastAPI background tasks
    
    Returns:
        ResponseSchema: Initial response with request accepted status
    
    Raises:
        HTTPException: If request validation fails or processing cannot be initiated
    
    Requirements: 1.1, 1.2, 1.3, 1.4, 1.5
    """
    logger.info(f"Received extraction request: {request.request_id}")
    
    try:
        # Validate and sanitize request data for security
        request_data = request.model_dump()
        try:
            request_data = validate_request_security(request_data)
        except ValueError as e:
            logger.warning(f"Security validation failed for request {request.request_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security validation failed: {str(e)}",
            )
        
        # Get state manager (create if not exists for testing)
        if not hasattr(app.state, 'state_manager'):
            app.state.state_manager = RequestStateManager()
        state_manager = app.state.state_manager
        
        # Get orchestrator (create if not exists for testing)
        if not hasattr(app.state, 'orchestrator'):
            from ..orchestrator import MultiAgentOrchestrator
            app.state.orchestrator = MultiAgentOrchestrator()
        orchestrator = app.state.orchestrator
        
        # Check if request_id already exists
        existing_state = await state_manager.get_request_state(request.request_id)
        if existing_state:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Request with ID {request.request_id} already exists",
            )
        
        # Initialize request state with sanitized data
        await state_manager.create_request(request.request_id, request_data)
        
        # Trigger pipeline execution in background
        background_tasks.add_task(
            _execute_pipeline_background,
            request.request_id,
            request,
            orchestrator,
            state_manager
        )
        
        logger.info(f"Request {request.request_id} accepted and queued for background processing")
        
        return ResponseSchema(
            request_id=request.request_id,
            status=ResponseStatus.PARTIAL,  # Use PARTIAL for processing state
            output_data={},
            metadata={
                "message": "Request accepted and queued for processing",
                "timestamp": time.time(),
                "state": "pending",
            },
            errors=[],
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing request {request.request_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process request: {str(e)}",
        )


@app.get(
    "/api/v1/extract/{request_id}",
    response_model=ResponseSchema,
    tags=["Extraction"],
)
async def get_extraction_status(
    request_id: str,
    api_key: str = Depends(verify_api_key),
) -> ResponseSchema:
    """
    Get the status of an extraction request.
    
    Retrieves the current state and results of a previously submitted
    extraction request.
    
    Args:
        request_id: Unique identifier of the extraction request
    
    Returns:
        ResponseSchema: Current status and results of the extraction
    
    Raises:
        HTTPException: If request_id is not found
    
    Requirements: 1.1, 11.1
    """
    logger.info(f"Status check for request: {request_id}")
    
    try:
        # Validate request_id for security
        try:
            SecurityValidator.validate_request_id(request_id)
        except ValueError as e:
            logger.warning(f"Invalid request_id format: {request_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid request_id format: {str(e)}",
            )
        
        # Get state manager (create if not exists for testing)
        if not hasattr(app.state, 'state_manager'):
            app.state.state_manager = RequestStateManager()
        state_manager = app.state.state_manager
        
        # Retrieve request state
        request_state = await state_manager.get_request_state(request_id)
        
        if not request_state:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Request with ID {request_id} not found",
            )
        
        # Convert state to response
        # Map internal state to ResponseStatus
        state_status = request_state.get("status", "pending")
        status_mapping = {
            "pending": ResponseStatus.PARTIAL,
            "processing": ResponseStatus.PARTIAL,
            "completed": ResponseStatus.SUCCESS,
            "failed": ResponseStatus.ERROR,
            "partial": ResponseStatus.PARTIAL,
        }
        response_status = status_mapping.get(state_status, ResponseStatus.PARTIAL)
        
        return ResponseSchema(
            request_id=request_id,
            status=response_status,
            output_data=request_state.get("output_data", {}),
            metadata=request_state.get("metadata", {}),
            errors=request_state.get("errors", []),
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving request {request_id}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to retrieve request status: {str(e)}",
        )
