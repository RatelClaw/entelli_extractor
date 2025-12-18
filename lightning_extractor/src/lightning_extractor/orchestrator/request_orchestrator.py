"""
Request Orchestrator implementation for the Lightning Data Extractor System.

Handles request processing, unique ID generation, and coordination of extraction pipelines
with streaming results delivery.
"""

import asyncio
import time
import uuid
from datetime import datetime
from typing import AsyncIterator, Dict, Any, List
import logging

from ..core.interfaces import RequestOrchestrator
from ..core.models import (
    ExtractionRequest,
    ExtractionResult,
    ExtractionContext,
    FieldResult,
    ValidationResult,
    PerformanceRequirements
)
from .intent_analyzer import IntentAnalyzer
from .pipeline_factory import PipelineFactory
from .stream_manager import StreamManager

logger = logging.getLogger(__name__)


class RequestOrchestratorImpl:
    """
    Main request orchestrator implementing the RequestOrchestrator protocol.
    
    Responsibilities:
    - Generate unique request IDs using UUID with timestamp and randomness
    - Parse intent and sector context through IntentAnalyzer
    - Route requests to appropriate pipelines via PipelineFactory
    - Coordinate streaming outputs through StreamManager
    - Track request processing metrics and performance
    """
    
    def __init__(
        self,
        intent_analyzer: IntentAnalyzer,
        pipeline_factory: PipelineFactory,
        stream_manager: StreamManager
    ):
        """
        Initialize orchestrator with dependency injection.
        
        Args:
            intent_analyzer: Analyzes user intent and sector context
            pipeline_factory: Creates appropriate extraction pipelines
            stream_manager: Manages streaming result coordination
        """
        self.intent_analyzer = intent_analyzer
        self.pipeline_factory = pipeline_factory
        self.stream_manager = stream_manager
        self._active_requests: Dict[str, Dict[str, Any]] = {}
        
    def generate_unique_id(self) -> str:
        """
        Generate unique request identifier using UUID with timestamp and randomness.
        
        Combines UUID4 (random) with timestamp to ensure uniqueness across
        distributed instances and provide temporal ordering.
        
        Returns:
            Unique request identifier string
        """
        # Generate UUID4 for randomness
        random_uuid = uuid.uuid4()
        
        # Add timestamp for temporal ordering and additional uniqueness
        timestamp = int(time.time() * 1000)  # milliseconds
        
        # Combine for maximum uniqueness
        unique_id = f"{timestamp}-{random_uuid.hex[:8]}"
        
        logger.debug(f"Generated unique request ID: {unique_id}")
        return unique_id
    
    async def process_request(
        self,
        request: ExtractionRequest
    ) -> AsyncIterator[ExtractionResult]:
        """
        Process extraction request with streaming results.
        
        Main orchestration method that:
        1. Generates unique ID if not provided
        2. Analyzes intent and sector context
        3. Routes to appropriate pipelines
        4. Streams results as they become available
        
        Args:
            request: Extraction request to process
            
        Yields:
            ExtractionResult: Streaming extraction results
            
        Raises:
            ValueError: If request validation fails
            RuntimeError: If processing fails
        """
        start_time = time.time()
        
        try:
            # Generate unique ID if not provided (Requirement 1.2)
            if not request.request_id:
                request.request_id = self.generate_unique_id()
                logger.info(f"Generated request ID: {request.request_id}")
            
            # Track active request
            self._active_requests[request.request_id] = {
                "start_time": start_time,
                "status": "processing",
                "intent": request.extraction_intent,
                "sector": request.target_sector
            }
            
            logger.info(
                f"Processing request {request.request_id} - "
                f"Intent: {request.extraction_intent}, Sector: {request.target_sector}"
            )
            
            # Analyze intent and sector context (Requirements 2.1, 2.2)
            context = await self.intent_analyzer.analyze(
                intent=request.extraction_intent,
                sector=request.target_sector,
                instructions=request.extraction_instructions,
                output_schema=request.desired_output_schema,
                optional_schema=request.optional_output_schema,
                performance_requirements=request.performance_requirements,
                request_id=request.request_id
            )
            
            logger.info(f"Intent analysis completed for request {request.request_id}")
            
            # Create appropriate pipelines based on context
            pipelines = await self.pipeline_factory.create_pipelines(
                context=context,
                data_sources=request.data_sources
            )
            
            logger.info(
                f"Created {len(pipelines)} pipelines for request {request.request_id}"
            )
            
            # Execute pipelines with streaming coordination
            accumulated_results = {}
            field_count = 0
            
            async for field_result in self.stream_manager.execute_parallel(
                pipelines, context
            ):
                field_count += 1
                accumulated_results[field_result.field_name] = field_result.data
                
                # Create streaming result
                current_time = time.time()
                execution_time = current_time - start_time
                
                # Basic validation for streaming result
                validation = ValidationResult(
                    is_complete=self._check_completeness(
                        accumulated_results, context.output_schema
                    ),
                    quality_score=self._calculate_quality_score(accumulated_results),
                    missing_required_fields=self._get_missing_fields(
                        accumulated_results, context.output_schema
                    ),
                    populated_optional_fields=self._get_populated_optional_fields(
                        accumulated_results, context.optional_schema
                    ),
                    quality_issues=[],
                    confidence_threshold_met=True  # Simplified for now
                )
                
                # Yield streaming result
                result = ExtractionResult(
                    request_id=request.request_id,
                    status="streaming" if not validation.is_complete else "complete",
                    data=accumulated_results.copy(),
                    confidence={field_result.field_name: field_result.confidence},
                    validation=validation,
                    execution_time=execution_time,
                    sources_used=[field_result.source],
                    errors=[],
                    metadata={
                        "fields_processed": field_count,
                        "pipelines_active": len(pipelines),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                )
                
                yield result
                
                # Early completion if quality threshold met and all required fields present
                if (validation.is_complete and 
                    validation.quality_score >= context.performance_requirements.quality_threshold):
                    logger.info(
                        f"Early completion for request {request.request_id} - "
                        f"Quality threshold met: {validation.quality_score}"
                    )
                    break
            
            # Final result
            final_time = time.time()
            final_execution_time = final_time - start_time
            
            final_validation = ValidationResult(
                is_complete=True,
                quality_score=self._calculate_quality_score(accumulated_results),
                missing_required_fields=[],
                populated_optional_fields=list(
                    set(accumulated_results.keys()) & set(context.optional_schema.keys())
                ),
                quality_issues=[],
                confidence_threshold_met=True
            )
            
            final_result = ExtractionResult(
                request_id=request.request_id,
                status="complete",
                data=accumulated_results,
                confidence={k: 1.0 for k in accumulated_results.keys()},  # Simplified
                validation=final_validation,
                execution_time=final_execution_time,
                sources_used=list(set(
                    source for pipeline in pipelines 
                    for source in getattr(pipeline, 'sources', [])
                )),
                errors=[],
                metadata={
                    "total_fields": len(accumulated_results),
                    "pipelines_executed": len(pipelines),
                    "completion_timestamp": datetime.utcnow().isoformat(),
                    "performance_met": final_execution_time <= context.performance_requirements.max_processing_time
                }
            )
            
            yield final_result
            
            # Update request tracking
            self._active_requests[request.request_id]["status"] = "complete"
            self._active_requests[request.request_id]["execution_time"] = final_execution_time
            
            logger.info(
                f"Request {request.request_id} completed in {final_execution_time:.2f}s"
            )
            
        except Exception as e:
            logger.error(f"Request {request.request_id} failed: {str(e)}")
            
            # Update request tracking
            if request.request_id in self._active_requests:
                self._active_requests[request.request_id]["status"] = "failed"
                self._active_requests[request.request_id]["error"] = str(e)
            
            # Yield error result
            error_result = ExtractionResult(
                request_id=request.request_id or "unknown",
                status="failed",
                data={},
                confidence={},
                validation=ValidationResult(
                    is_complete=False,
                    quality_score=0.0,
                    missing_required_fields=[],
                    populated_optional_fields=[],
                    quality_issues=[f"Processing failed: {str(e)}"],
                    confidence_threshold_met=False
                ),
                execution_time=time.time() - start_time,
                sources_used=[],
                errors=[str(e)],
                metadata={"error_timestamp": datetime.utcnow().isoformat()}
            )
            
            yield error_result
            raise
    
    def _check_completeness(
        self, 
        results: Dict[str, Any], 
        required_schema: Dict[str, Any]
    ) -> bool:
        """Check if all required fields are present."""
        required_fields = set(required_schema.keys())
        present_fields = set(results.keys())
        return required_fields.issubset(present_fields)
    
    def _get_missing_fields(
        self, 
        results: Dict[str, Any], 
        required_schema: Dict[str, Any]
    ) -> List[str]:
        """Get list of missing required fields."""
        required_fields = set(required_schema.keys())
        present_fields = set(results.keys())
        return list(required_fields - present_fields)
    
    def _get_populated_optional_fields(
        self, 
        results: Dict[str, Any], 
        optional_schema: Dict[str, Any]
    ) -> List[str]:
        """Get list of populated optional fields."""
        optional_fields = set(optional_schema.keys())
        present_fields = set(results.keys())
        return list(optional_fields & present_fields)
    
    def _calculate_quality_score(self, results: Dict[str, Any]) -> float:
        """Calculate basic quality score based on field population."""
        if not results:
            return 0.0
        
        # Simple quality metric: ratio of non-null values
        non_null_count = sum(1 for v in results.values() if v is not None)
        return non_null_count / len(results)
    
    def get_active_requests(self) -> Dict[str, Dict[str, Any]]:
        """Get information about currently active requests."""
        return self._active_requests.copy()
    
    def get_request_status(self, request_id: str) -> Dict[str, Any]:
        """Get status information for a specific request."""
        return self._active_requests.get(request_id, {})