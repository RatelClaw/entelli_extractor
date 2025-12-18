"""
Real-Time Output Synthesis Engine for the Lightning Data Extractor System.

This module implements the core synthesis engine that merges results in real-time,
validates completeness, and streams progressive outputs with quality tracking.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Any, AsyncIterator, Dict, List, Optional, Set
from pydantic import BaseModel, Field

from ..core.models import (
    ExtractionContext,
    FieldResult,
    SynthesisResult,
    ValidationResult
)
from .validation import OutputValidator, ConfidenceCalculator, ValidationConfig, DataLineageTracker

logger = logging.getLogger(__name__)


class MergeStrategy(BaseModel):
    """Configuration for result merging strategy."""
    conflict_resolution: str = Field(default="highest_confidence", description="Strategy for resolving conflicts")
    merge_timeout: float = Field(default=30.0, ge=1.0, description="Timeout for merge operations")
    enable_progressive_delivery: bool = Field(default=True, description="Enable progressive result delivery")
    quality_threshold: float = Field(default=0.8, ge=0.0, le=1.0, description="Quality threshold for completion")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Confidence threshold")


class SynthesisProgress(BaseModel):
    """Progress tracking for synthesis operations."""
    total_expected_fields: int = Field(..., description="Total number of expected fields")
    completed_fields: int = Field(default=0, description="Number of completed fields")
    failed_fields: int = Field(default=0, description="Number of failed fields")
    progress_percentage: float = Field(default=0.0, description="Progress percentage")
    start_time: datetime = Field(default_factory=datetime.utcnow)
    last_update: datetime = Field(default_factory=datetime.utcnow)
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")


class ResultMerger:
    """Handles merging of field results with conflict resolution."""
    
    def __init__(self, strategy: MergeStrategy):
        self.strategy = strategy
        self._field_sources: Dict[str, List[str]] = {}
        self._field_history: Dict[str, List[FieldResult]] = {}
    
    async def merge_field_result(
        self,
        accumulated_results: Dict[str, Any],
        field_result: FieldResult,
        context: ExtractionContext
    ) -> Dict[str, Any]:
        """
        Merge a new field result into accumulated results.
        
        Args:
            accumulated_results: Current accumulated results
            field_result: New field result to merge
            context: Extraction context
            
        Returns:
            Updated accumulated results
        """
        field_name = field_result.field_name
        
        # Track field history for conflict resolution
        if field_name not in self._field_history:
            self._field_history[field_name] = []
        self._field_history[field_name].append(field_result)
        
        # Track sources
        if field_name not in self._field_sources:
            self._field_sources[field_name] = []
        if field_result.source not in self._field_sources[field_name]:
            self._field_sources[field_name].append(field_result.source)
        
        # Handle errors
        if field_result.error:
            logger.warning(f"Field {field_name} has error: {field_result.error}")
            # Don't merge error results unless no other data exists
            if field_name not in accumulated_results:
                accumulated_results[field_name] = None
            return accumulated_results
        
        # Check if field already exists
        if field_name in accumulated_results:
            # Resolve conflict based on strategy
            existing_value = accumulated_results[field_name]
            new_value = field_result.data
            
            resolved_value = await self._resolve_conflict(
                field_name, existing_value, new_value, field_result, context
            )
            accumulated_results[field_name] = resolved_value
        else:
            # First value for this field
            accumulated_results[field_name] = field_result.data
        
        logger.debug(f"Merged field {field_name} from source {field_result.source}")
        return accumulated_results
    
    async def _resolve_conflict(
        self,
        field_name: str,
        existing_value: Any,
        new_value: Any,
        new_result: FieldResult,
        context: ExtractionContext
    ) -> Any:
        """Resolve conflicts between existing and new values."""
        
        if self.strategy.conflict_resolution == "highest_confidence":
            # Find the result with highest confidence
            field_history = self._field_history[field_name]
            highest_confidence_result = max(field_history, key=lambda r: r.confidence)
            return highest_confidence_result.data
        
        elif self.strategy.conflict_resolution == "most_recent":
            # Use the most recent value
            return new_value
        
        elif self.strategy.conflict_resolution == "merge_lists":
            # Merge if both are lists
            if isinstance(existing_value, list) and isinstance(new_value, list):
                # Combine and deduplicate
                combined = existing_value + new_value
                return list(dict.fromkeys(combined))  # Preserve order while deduplicating
            return new_value
        
        elif self.strategy.conflict_resolution == "prefer_structured":
            # Prefer structured data sources over unstructured
            if "structured" in new_result.source.lower():
                return new_value
            return existing_value
        
        else:
            # Default: use new value
            return new_value
    
    def get_field_sources(self, field_name: str) -> List[str]:
        """Get all sources that contributed to a field."""
        return self._field_sources.get(field_name, [])
    
    def get_all_sources(self) -> Dict[str, List[str]]:
        """Get all field sources."""
        return self._field_sources.copy()
    
    def get_field_confidence_history(self, field_name: str) -> List[float]:
        """Get confidence history for a field."""
        if field_name not in self._field_history:
            return []
        return [result.confidence for result in self._field_history[field_name]]


class RealTimeOutputSynthesis:
    """
    Real-time output synthesis engine that merges results as they arrive,
    validates completeness, and streams progressive outputs.
    """
    
    def __init__(
        self,
        merger: Optional[ResultMerger] = None,
        validator: Optional[OutputValidator] = None,
        confidence_calculator: Optional[ConfidenceCalculator] = None,
        stream_manager: Optional['StreamManager'] = None,
        merge_strategy: Optional[MergeStrategy] = None,
        validation_config: Optional[ValidationConfig] = None
    ):
        """
        Initialize the real-time synthesis engine.
        
        Args:
            merger: Result merger instance
            validator: Output validator instance
            confidence_calculator: Confidence calculator instance
            stream_manager: Stream manager instance
            merge_strategy: Merge strategy configuration
            validation_config: Validation configuration
        """
        self.merge_strategy = merge_strategy or MergeStrategy()
        self.merger = merger or ResultMerger(self.merge_strategy)
        
        # Initialize validation components
        validation_config = validation_config or ValidationConfig()
        self.validator = validator or OutputValidator(validation_config)
        self.confidence_calculator = confidence_calculator or ConfidenceCalculator(validation_config)
        self.lineage_tracker = DataLineageTracker(validation_config)
        
        self.stream_manager = stream_manager
        
        self._synthesis_progress: Dict[str, SynthesisProgress] = {}
        self._active_syntheses: Dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()
        self._stream_counter = 0
    
    async def synthesize_streaming(
        self,
        field_results: AsyncIterator[FieldResult],
        context: ExtractionContext
    ) -> AsyncIterator[SynthesisResult]:
        """
        Synthesize results with real-time streaming.
        
        Args:
            field_results: Stream of field results to synthesize
            context: Extraction context
            
        Yields:
            SynthesisResult: Progressive synthesis results
        """
        request_id = context.request_id
        
        # Initialize progress tracking
        expected_fields = set(context.output_schema.keys())
        if context.optional_schema:
            expected_fields.update(context.optional_schema.keys())
        
        progress = SynthesisProgress(total_expected_fields=len(expected_fields))
        self._synthesis_progress[request_id] = progress
        
        accumulated_results = {}
        seen_fields = set()
        synthesis_start_time = time.time()
        
        logger.info(f"Starting real-time synthesis for request {request_id}")
        
        try:
            async for field_result in field_results:
                # Merge new result
                accumulated_results = await self.merger.merge_field_result(
                    accumulated_results, field_result, context
                )
                
                # Track progress
                if field_result.field_name not in seen_fields:
                    seen_fields.add(field_result.field_name)
                    progress.completed_fields = len(seen_fields)
                    progress.progress_percentage = (progress.completed_fields / progress.total_expected_fields) * 100
                    progress.last_update = datetime.utcnow()
                    
                    # Estimate completion time
                    elapsed_time = time.time() - synthesis_start_time
                    if progress.completed_fields > 0:
                        avg_time_per_field = elapsed_time / progress.completed_fields
                        remaining_fields = progress.total_expected_fields - progress.completed_fields
                        estimated_seconds = avg_time_per_field * remaining_fields
                        progress.estimated_completion = datetime.utcnow() + timedelta(seconds=estimated_seconds)
                
                # Track data lineage
                self.lineage_tracker.track_field_extraction(
                    field_result.field_name,
                    field_result.source,
                    "synthesis_merge",
                    field_result.confidence
                )
                
                # Validate current state
                validation = await self.validator.validate_partial(accumulated_results, context)
                
                # Calculate confidence
                confidence = await self.confidence_calculator.calculate(
                    accumulated_results, 
                    context,
                    self.merger.get_all_sources(),
                    self.merger._field_history
                )
                
                # Create synthesis result
                synthesis_result = SynthesisResult(
                    request_id=request_id,
                    data=accumulated_results.copy(),
                    confidence=confidence,
                    validation=validation,
                    is_complete=validation.is_complete,
                    timestamp=datetime.utcnow(),
                    sources=self.merger.get_all_sources(),
                    execution_metrics={
                        "synthesis_time": time.time() - synthesis_start_time,
                        "fields_processed": len(seen_fields),
                        "progress_percentage": progress.progress_percentage
                    }
                )
                
                # Stream partial result
                yield synthesis_result
                
                # Check for early completion
                if (validation.is_complete and 
                    validation.quality_score >= self.merge_strategy.quality_threshold):
                    logger.info(f"Early completion detected for request {request_id}")
                    break
                
                # Check for timeout
                if time.time() - synthesis_start_time > self.merge_strategy.merge_timeout:
                    logger.warning(f"Synthesis timeout reached for request {request_id}")
                    break
            
            # Final synthesis result
            final_validation = await self.validator.validate_complete(accumulated_results, context)
            final_confidence = await self.confidence_calculator.calculate(
                accumulated_results, 
                context,
                self.merger.get_all_sources(),
                self.merger._field_history
            )
            
            final_result = SynthesisResult(
                request_id=request_id,
                data=accumulated_results,
                confidence=final_confidence,
                validation=final_validation,
                is_complete=True,  # Mark as complete regardless of validation
                timestamp=datetime.utcnow(),
                sources=self.merger.get_all_sources(),
                execution_metrics={
                    "total_synthesis_time": time.time() - synthesis_start_time,
                    "total_fields_processed": len(seen_fields),
                    "final_progress_percentage": progress.progress_percentage
                }
            )
            
            yield final_result
            
            logger.info(
                f"Synthesis completed for request {request_id} in "
                f"{time.time() - synthesis_start_time:.2f}s"
            )
            
        except Exception as e:
            logger.error(f"Synthesis failed for request {request_id}: {e}")
            
            # Create error result
            error_validation = ValidationResult(
                is_complete=False,
                quality_score=0.0,
                missing_required_fields=list(expected_fields - seen_fields),
                populated_optional_fields=[],
                quality_issues=[f"Synthesis error: {str(e)}"],
                confidence_threshold_met=False
            )
            
            error_result = SynthesisResult(
                request_id=request_id,
                data=accumulated_results,
                confidence={},
                validation=error_validation,
                is_complete=False,
                timestamp=datetime.utcnow(),
                sources=self.merger.get_all_sources(),
                execution_metrics={
                    "error": str(e),
                    "synthesis_time": time.time() - synthesis_start_time
                }
            )
            
            yield error_result
            raise
        
        finally:
            # Cleanup
            if request_id in self._synthesis_progress:
                del self._synthesis_progress[request_id]
    
    def get_lineage_summary(self) -> Dict[str, Dict[str, Any]]:
        """Get data lineage summary for all fields."""
        return self.lineage_tracker.get_lineage_summary()
    
    def get_field_lineage(self, field_name: str):
        """Get detailed lineage for a specific field."""
        return self.lineage_tracker.get_field_lineage(field_name)
    
    def get_synthesis_progress(self, request_id: str) -> Optional[SynthesisProgress]:
        """Get synthesis progress for a specific request."""
        return self._synthesis_progress.get(request_id)
    
    def get_all_synthesis_progress(self) -> Dict[str, SynthesisProgress]:
        """Get synthesis progress for all active requests."""
        return self._synthesis_progress.copy()
    
    async def cancel_synthesis(self, request_id: str) -> bool:
        """Cancel an active synthesis operation."""
        if request_id in self._active_syntheses:
            task = self._active_syntheses[request_id]
            task.cancel()
            
            try:
                await task
            except asyncio.CancelledError:
                pass
            
            # Cleanup
            del self._active_syntheses[request_id]
            if request_id in self._synthesis_progress:
                del self._synthesis_progress[request_id]
            
            logger.info(f"Synthesis {request_id} cancelled")
            return True
        
        return False
    
    def is_synthesis_active(self, request_id: str) -> bool:
        """Check if synthesis is active for a request."""
        return request_id in self._active_syntheses
    
    def get_active_synthesis_count(self) -> int:
        """Get the number of active synthesis operations."""
        return len(self._active_syntheses)