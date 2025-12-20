"""
Simple Request Handler for flexible data isolation and processing.

This module implements the SimpleRequestHandler class that accepts minimal request parameters
and coordinates with ProcessingModeSelector for automatic mode selection and processing.
"""

import logging
import uuid
from typing import AsyncIterator, Optional, Dict, Any, List
from datetime import datetime

from .models import (
    SimpleExtractionRequest,
    ProcessingContext,
    ProcessingResult,
    ProcessingMode,
    QualityRequirements
)
from .processing_mode_selector import ProcessingModeSelector
from .exceptions import ProcessingError, ValidationError

logger = logging.getLogger(__name__)


class SimpleRequestHandler:
    """
    Handles simple extraction requests with minimal parameters.
    
    Responsibilities:
    - Accept minimal request parameters (extraction_intent, desired_output, optional user_id)
    - Validate request structure and parameters
    - Route to appropriate processing mode using ProcessingModeSelector
    - Handle optional user_id parameter for data isolation
    - Generate request IDs and create processing contexts
    - Coordinate with quality evaluation and response management (future integration)
    """
    
    def __init__(
        self,
        mode_selector: Optional[ProcessingModeSelector] = None,
        base_data_path: str = "raw_input",
        client_id: str = "default",
        resource_id: str = "default"
    ):
        """
        Initialize the SimpleRequestHandler.
        
        Args:
            mode_selector: ProcessingModeSelector instance (created if not provided)
            base_data_path: Base path for data storage
            client_id: Client identifier for multi-tenant support
            resource_id: Resource identifier for data organization
        """
        self.mode_selector = mode_selector or ProcessingModeSelector(
            base_data_path=base_data_path,
            client_id=client_id,
            resource_id=resource_id
        )
        self.base_data_path = base_data_path
        self.client_id = client_id
        self.resource_id = resource_id
        
        logger.info(f"SimpleRequestHandler initialized with client_id: {client_id}, resource_id: {resource_id}")
    
    async def process_request(
        self,
        request: SimpleExtractionRequest
    ) -> AsyncIterator[ProcessingResult]:
        """
        Process a simple extraction request with automatic mode selection.
        
        Args:
            request: SimpleExtractionRequest with minimal required parameters
            
        Yields:
            ProcessingResult: Streaming results during processing
            
        Raises:
            ValidationError: If request validation fails
            ProcessingError: If processing fails
        """
        try:
            # Validate the request
            await self._validate_request(request)
            
            # Select processing mode
            processing_mode = self.mode_selector.select_mode(request)
            logger.info(f"Selected processing mode: {processing_mode} for request with intent: {request.extraction_intent}")
            
            # Create processing context
            context = self._create_processing_context(request, processing_mode)
            logger.info(f"Created processing context with request_id: {context.request_id}")
            
            # Yield initial processing result
            yield ProcessingResult(
                request_id=context.request_id,
                status="processing",
                data={},
                quality_score=0.0,
                is_final=False,
                processing_mode=processing_mode,
                user_id=request.user_id,
                session_id=request.session_id,
                source_type=request.source_type,
                event_id=request.event_id,
                datetime_utc=request.datetime_utc,
                org_id=request.org_id,
                execution_time=0.0,
                retry_attempt=1
            )
            
            # Process with the selected mode (placeholder for now - will integrate with actual processing pipeline)
            async for result in self._process_with_mode(context):
                yield result
                
        except Exception as e:
            logger.error(f"Error processing request: {e}")
            # Generate a request ID for error reporting
            error_request_id = str(uuid.uuid4())
            
            # Yield error result
            error_result = ProcessingResult(
                request_id=error_request_id,
                status="failed",
                data={"error": str(e)},
                quality_score=0.0,
                is_final=True,
                processing_mode=ProcessingMode.GENERAL,  # Default mode for errors
                user_id=request.user_id,
                session_id=request.session_id,
                source_type=request.source_type,
                event_id=request.event_id,
                datetime_utc=request.datetime_utc,
                org_id=request.org_id,
                feedback=f"Processing failed: {str(e)}"
            )
            yield error_result
            raise ProcessingError(f"Failed to process request: {e}")
    
    async def _validate_request(self, request: SimpleExtractionRequest) -> None:
        """
        Validate the simple extraction request.
        
        Args:
            request: The request to validate
            
        Raises:
            ValidationError: If validation fails
        """
        try:
            # Basic validation is handled by Pydantic model validation
            # Additional business logic validation can be added here
            
            # Validate that desired_output has at least one required field
            if not request.desired_output.required_fields:
                raise ValidationError("At least one required field must be specified in desired_output")
            
            # Validate extraction intent
            allowed_intents = ['persona', 'knowledge_graph', 'financial', 'document_rag', 'custom']
            if request.extraction_intent not in allowed_intents:
                raise ValidationError(f"Invalid extraction_intent: {request.extraction_intent}. Allowed values: {allowed_intents}")
            
            # Validate sector if provided
            if request.sector:
                allowed_sectors = ['banking', 'healthcare', 'finance', 'education', 'retail', 'technology', 'general']
                if request.sector not in allowed_sectors:
                    raise ValidationError(f"Invalid sector: {request.sector}. Allowed values: {allowed_sectors}")
            
            logger.debug(f"Request validation passed for intent: {request.extraction_intent}")
            
        except Exception as e:
            logger.error(f"Request validation failed: {e}")
            raise ValidationError(f"Request validation failed: {e}")
    
    def _create_processing_context(
        self,
        request: SimpleExtractionRequest,
        processing_mode: ProcessingMode
    ) -> ProcessingContext:
        """
        Create a ProcessingContext from the request and selected mode.
        
        Args:
            request: The extraction request
            processing_mode: Selected processing mode
            
        Returns:
            ProcessingContext: Context for processing
        """
        # Generate unique request ID
        request_id = self._generate_request_id()
        
        # Extract quality requirements from desired output
        quality_requirements = self._extract_quality_requirements(request)
        
        # Create processing context
        context = ProcessingContext(
            request_id=request_id,
            extraction_intent=request.extraction_intent,
            desired_output=request.desired_output,
            user_id=request.user_id,
            sector=request.sector,
            processing_mode=processing_mode,
            quality_requirements=quality_requirements,
            session_id=request.session_id,
            source_type=request.source_type,
            event_id=request.event_id,
            datetime_utc=request.datetime_utc or datetime.utcnow(),
            org_id=request.org_id
        )
        
        logger.debug(f"Created processing context: {context.request_id} with mode: {processing_mode}")
        return context
    
    def _extract_quality_requirements(self, request: SimpleExtractionRequest) -> QualityRequirements:
        """
        Extract quality requirements from the desired output schema.
        
        Args:
            request: The extraction request
            
        Returns:
            QualityRequirements: Quality evaluation requirements
        """
        return QualityRequirements(
            required_fields=list(request.desired_output.required_fields.keys()),
            optional_fields=list(request.desired_output.optional_fields.keys()),
            minimum_score=0.8,  # Default quality threshold
            max_retry_attempts=3  # Default retry attempts
        )
    
    def _generate_request_id(self) -> str:
        """
        Generate a unique request identifier.
        
        Returns:
            str: Unique request ID
        """
        return str(uuid.uuid4())
    
    async def _process_with_mode(self, context: ProcessingContext) -> AsyncIterator[ProcessingResult]:
        """
        Process the request using the selected processing mode.
        
        This is a placeholder implementation that will be integrated with the actual
        processing pipeline in future tasks.
        
        Args:
            context: Processing context
            
        Yields:
            ProcessingResult: Processing results
        """
        try:
            # Get processing strategy for the selected mode
            strategy = self.mode_selector.get_processing_strategy(context.processing_mode, 
                                                                SimpleExtractionRequest(
                                                                    extraction_intent=context.extraction_intent,
                                                                    desired_output=context.desired_output,
                                                                    user_id=context.user_id,
                                                                    sector=context.sector
                                                                ))
            
            logger.info(f"Using processing strategy: {strategy.get('description', 'Unknown')}")
            
            # Simulate processing stages (placeholder implementation)
            stages = ["data_loading", "extraction", "quality_evaluation", "synthesis"]
            
            for i, stage in enumerate(stages):
                # Simulate processing time
                import asyncio
                await asyncio.sleep(0.1)  # Small delay to simulate processing
                
                # Calculate progress
                progress = (i + 1) / len(stages)
                quality_score = min(0.9, progress * 0.9)  # Simulate improving quality
                
                # Create intermediate result
                intermediate_data = {
                    "stage": stage,
                    "progress": progress,
                    "processing_mode": context.processing_mode.value,
                    "strategy": strategy.get('description', 'Unknown'),
                    "data_path": str(strategy.get('data_path', 'Unknown')),
                    "user_filtering": strategy.get('user_filtering', False),
                    "isolation_enabled": strategy.get('isolation_enabled', False)
                }
                
                # Add warning if applicable
                if 'warning' in strategy:
                    intermediate_data['warning'] = strategy['warning']
                
                is_final = (i == len(stages) - 1)
                status = "complete" if is_final else "intermediate"
                
                result = ProcessingResult(
                    request_id=context.request_id,
                    status=status,
                    data=intermediate_data,
                    quality_score=quality_score,
                    is_final=is_final,
                    processing_mode=context.processing_mode,
                    user_id=context.user_id,
                    session_id=context.session_id,
                    source_type=context.source_type,
                    event_id=context.event_id,
                    datetime_utc=context.datetime_utc,
                    org_id=context.org_id,
                    execution_time=(i + 1) * 0.1,
                    sources_used=[str(strategy.get('data_path', 'Unknown'))],
                    retry_attempt=1,
                    estimated_completion_time=datetime.utcnow() if not is_final else None
                )
                
                yield result
                
                if is_final:
                    logger.info(f"Processing completed for request: {context.request_id}")
                    break
                    
        except Exception as e:
            logger.error(f"Error in processing with mode {context.processing_mode}: {e}")
            # Yield error result
            error_result = ProcessingResult(
                request_id=context.request_id,
                status="failed",
                data={"error": str(e), "stage": "processing"},
                quality_score=0.0,
                is_final=True,
                processing_mode=context.processing_mode,
                user_id=context.user_id,
                feedback=f"Processing failed during execution: {str(e)}"
            )
            yield error_result
            raise
    
    def get_supported_intents(self) -> List[str]:
        """
        Get list of supported extraction intents.
        
        Returns:
            List[str]: Supported extraction intents
        """
        return ['persona', 'knowledge_graph', 'financial', 'document_rag', 'custom']
    
    def get_supported_sectors(self) -> List[str]:
        """
        Get list of supported sectors.
        
        Returns:
            List[str]: Supported sectors
        """
        return ['banking', 'healthcare', 'finance', 'education', 'retail', 'technology', 'general']
    
    def validate_mode_compatibility(self, request: SimpleExtractionRequest, mode: ProcessingMode) -> bool:
        """
        Validate that the selected mode is compatible with the request.
        
        Args:
            request: The extraction request
            mode: Selected processing mode
            
        Returns:
            bool: True if mode is compatible with request
        """
        return self.mode_selector.validate_mode_requirements(mode, request)
    
    def get_processing_info(self, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """
        Get processing information for a request without actually processing it.
        
        Args:
            request: The extraction request
            
        Returns:
            Dict[str, Any]: Processing information including selected mode and strategy
        """
        try:
            # Select processing mode
            processing_mode = self.mode_selector.select_mode(request)
            
            # Get processing strategy
            strategy = self.mode_selector.get_processing_strategy(processing_mode, request)
            
            return {
                "selected_mode": processing_mode.value,
                "mode_description": self.mode_selector.get_mode_description(processing_mode),
                "strategy": strategy,
                "data_path": str(strategy.get('data_path', 'Unknown')),
                "user_filtering": strategy.get('user_filtering', False),
                "isolation_enabled": strategy.get('isolation_enabled', False),
                "cache_key_prefix": strategy.get('cache_key_prefix', 'unknown'),
                "warning": strategy.get('warning')
            }
            
        except Exception as e:
            logger.error(f"Error getting processing info: {e}")
            return {
                "error": str(e),
                "selected_mode": "unknown",
                "mode_description": "Error occurred during mode selection"
            }