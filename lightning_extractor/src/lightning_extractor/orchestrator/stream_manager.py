"""
Stream Manager for the Lightning Data Extractor System.

Manages parallel execution of pipelines and streaming of results with
advanced coordination, progress tracking, and quality-based early completion.
"""

import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Any, List, AsyncIterator, Dict, Optional, Set, Callable
from pydantic import BaseModel, Field
from enum import Enum

from ..core.models import ExtractionContext, FieldResult, SynthesisResult
from .pipeline_factory import BasePipeline
from .validation import ValidationConfig, OutputValidator, ConfidenceCalculator

logger = logging.getLogger(__name__)


class StreamStatus(str, Enum):
    """Status of streaming operations."""
    INITIALIZING = "initializing"
    RUNNING = "running"
    COMPLETING = "completing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StreamCoordinationConfig(BaseModel):
    """Configuration for stream coordination."""
    max_parallel_pipelines: int = Field(default=10, ge=1, le=50, description="Maximum parallel pipelines")
    progress_update_interval: float = Field(default=1.0, ge=0.1, description="Progress update interval in seconds")
    early_completion_threshold: float = Field(default=0.9, ge=0.5, le=1.0, description="Quality threshold for early completion")
    pipeline_timeout: float = Field(default=300.0, ge=30.0, description="Pipeline timeout in seconds")
    enable_quality_monitoring: bool = Field(default=True, description="Enable quality-based monitoring")
    consolidation_delay: float = Field(default=2.0, ge=0.0, description="Delay before final consolidation")


class PipelineProgress(BaseModel):
    """Progress information for individual pipelines."""
    pipeline_id: str = Field(..., description="Pipeline identifier")
    status: StreamStatus = Field(default=StreamStatus.INITIALIZING, description="Pipeline status")
    start_time: datetime = Field(default_factory=datetime.utcnow)
    completion_time: Optional[datetime] = Field(None, description="Completion timestamp")
    results_count: int = Field(default=0, description="Number of results produced")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    estimated_completion: Optional[datetime] = Field(None, description="Estimated completion time")


class StreamCoordinationMetrics(BaseModel):
    """Metrics for stream coordination performance."""
    total_pipelines: int = Field(default=0, description="Total number of pipelines")
    active_pipelines: int = Field(default=0, description="Currently active pipelines")
    completed_pipelines: int = Field(default=0, description="Successfully completed pipelines")
    failed_pipelines: int = Field(default=0, description="Failed pipelines")
    total_results_processed: int = Field(default=0, description="Total results processed")
    average_pipeline_duration: float = Field(default=0.0, description="Average pipeline duration")
    quality_score: float = Field(default=0.0, description="Current quality score")
    early_completions: int = Field(default=0, description="Number of early completions")


class StreamManager:
    """
    Advanced stream manager that coordinates parallel pipeline execution
    with progress tracking, quality monitoring, and early completion detection.
    """
    
    def __init__(
        self,
        config: Optional[StreamCoordinationConfig] = None,
        validator: Optional[OutputValidator] = None,
        confidence_calculator: Optional[ConfidenceCalculator] = None
    ):
        """Initialize stream manager with advanced coordination capabilities."""
        self.config = config or StreamCoordinationConfig()
        self.validator = validator
        self.confidence_calculator = confidence_calculator
        
        self._pipeline_progress: Dict[str, PipelineProgress] = {}
        self._metrics = StreamCoordinationMetrics()
        self._active_streams: Dict[str, asyncio.Task] = {}
        self._completion_callbacks: List[Callable] = []
        self._lock = asyncio.Lock()
        self._stream_counter = 0
    
    async def execute_parallel(
        self,
        pipelines: List[BasePipeline],
        context: ExtractionContext
    ) -> AsyncIterator[FieldResult]:
        """
        Execute pipelines in parallel with advanced coordination and streaming.
        
        Args:
            pipelines: List of pipelines to execute
            context: Extraction context
            
        Yields:
            FieldResult: Individual field results as they complete
        """
        if not pipelines:
            logger.warning("No pipelines to execute")
            return
        
        stream_id = self._generate_stream_id()
        logger.info(f"Starting coordinated parallel execution of {len(pipelines)} pipelines (stream: {stream_id})")
        
        # Initialize metrics
        async with self._lock:
            self._metrics.total_pipelines = len(pipelines)
            self._metrics.active_pipelines = len(pipelines)
        
        # Create pipeline progress tracking
        pipeline_tasks = {}
        for i, pipeline in enumerate(pipelines):
            pipeline_id = f"{stream_id}_pipeline_{i}"
            progress = PipelineProgress(pipeline_id=pipeline_id)
            self._pipeline_progress[pipeline_id] = progress
            
            task = asyncio.create_task(
                self._execute_pipeline_with_coordination(pipeline, pipeline_id, context)
            )
            pipeline_tasks[pipeline_id] = task
        
        # Start progress monitoring
        progress_task = asyncio.create_task(
            self._monitor_progress(stream_id, context)
        )
        
        try:
            # Stream results as they complete with quality monitoring
            async for result in self._coordinate_streaming(pipeline_tasks, context, stream_id):
                yield result
        
        finally:
            # Cleanup
            progress_task.cancel()
            try:
                await progress_task
            except asyncio.CancelledError:
                pass
            
            # Clean up progress tracking
            for pipeline_id in list(self._pipeline_progress.keys()):
                if pipeline_id.startswith(stream_id):
                    del self._pipeline_progress[pipeline_id]
            
            logger.info(f"Stream {stream_id} coordination completed")
    
    async def _coordinate_streaming(
        self,
        pipeline_tasks: Dict[str, asyncio.Task],
        context: ExtractionContext,
        stream_id: str
    ) -> AsyncIterator[FieldResult]:
        """Coordinate streaming with quality monitoring and early completion."""
        
        accumulated_results = {}
        quality_scores = []
        completed_pipelines = 0
        
        # Use asyncio.as_completed for streaming results
        for task in asyncio.as_completed(pipeline_tasks.values()):
            try:
                pipeline_id, pipeline_results = await task
                completed_pipelines += 1
                
                # Update pipeline progress
                if pipeline_id in self._pipeline_progress:
                    progress = self._pipeline_progress[pipeline_id]
                    progress.status = StreamStatus.COMPLETED
                    progress.completion_time = datetime.utcnow()
                    progress.results_count = len(pipeline_results)
                
                # Update metrics
                async with self._lock:
                    self._metrics.completed_pipelines += 1
                    self._metrics.active_pipelines = max(0, self._metrics.active_pipelines - 1)
                    self._metrics.total_results_processed += len(pipeline_results)
                
                logger.info(
                    f"Pipeline {pipeline_id} completed with {len(pipeline_results)} results "
                    f"({completed_pipelines}/{len(pipeline_tasks)} total)"
                )
                
                # Yield each field result and accumulate for quality assessment
                for field_result in pipeline_results:
                    accumulated_results[field_result.field_name] = field_result.data
                    yield field_result
                
                # Assess quality if validator is available
                if self.validator and self.config.enable_quality_monitoring:
                    validation_result = await self.validator.validate_partial(
                        accumulated_results, context
                    )
                    quality_scores.append(validation_result.quality_score)
                    
                    # Update metrics
                    async with self._lock:
                        self._metrics.quality_score = validation_result.quality_score
                    
                    # Check for early completion
                    if (validation_result.quality_score >= self.config.early_completion_threshold and
                        validation_result.is_complete):
                        
                        logger.info(
                            f"Early completion detected for stream {stream_id} "
                            f"(quality: {validation_result.quality_score:.2f})"
                        )
                        
                        # Cancel remaining tasks
                        await self._cancel_remaining_tasks(pipeline_tasks, completed_pipelines)
                        
                        async with self._lock:
                            self._metrics.early_completions += 1
                        
                        break
                
            except Exception as e:
                # Find the failed pipeline
                failed_pipeline_id = None
                for pid, ptask in pipeline_tasks.items():
                    if ptask == task:
                        failed_pipeline_id = pid
                        break
                
                if failed_pipeline_id and failed_pipeline_id in self._pipeline_progress:
                    progress = self._pipeline_progress[failed_pipeline_id]
                    progress.status = StreamStatus.FAILED
                    progress.error_message = str(e)
                    progress.completion_time = datetime.utcnow()
                
                async with self._lock:
                    self._metrics.failed_pipelines += 1
                    self._metrics.active_pipelines = max(0, self._metrics.active_pipelines - 1)
                
                logger.error(f"Pipeline {failed_pipeline_id} failed: {str(e)}")
                # Continue with other pipelines
                continue
        
        # Final consolidation
        await self._perform_final_consolidation(accumulated_results, context, stream_id)
    
    async def _cancel_remaining_tasks(
        self,
        pipeline_tasks: Dict[str, asyncio.Task],
        completed_count: int
    ):
        """Cancel remaining pipeline tasks for early completion."""
        cancelled_count = 0
        
        for pipeline_id, task in pipeline_tasks.items():
            if not task.done():
                task.cancel()
                cancelled_count += 1
                
                # Update progress
                if pipeline_id in self._pipeline_progress:
                    progress = self._pipeline_progress[pipeline_id]
                    progress.status = StreamStatus.CANCELLED
                    progress.completion_time = datetime.utcnow()
        
        if cancelled_count > 0:
            logger.info(f"Cancelled {cancelled_count} remaining pipeline tasks for early completion")
        
        # Wait for cancellation to complete
        for task in pipeline_tasks.values():
            if not task.done():
                try:
                    await task
                except asyncio.CancelledError:
                    pass
    
    async def _perform_final_consolidation(
        self,
        accumulated_results: Dict[str, Any],
        context: ExtractionContext,
        stream_id: str
    ):
        """Perform final consolidation logic for complete results."""
        
        if self.config.consolidation_delay > 0:
            logger.debug(f"Waiting {self.config.consolidation_delay}s for final consolidation")
            await asyncio.sleep(self.config.consolidation_delay)
        
        # Final validation if validator is available
        if self.validator:
            final_validation = await self.validator.validate_complete(
                accumulated_results, context
            )
            
            logger.info(
                f"Final consolidation for stream {stream_id}: "
                f"quality={final_validation.quality_score:.2f}, "
                f"complete={final_validation.is_complete}"
            )
        
        # Execute completion callbacks
        for callback in self._completion_callbacks:
            try:
                await callback(stream_id, accumulated_results, context)
            except Exception as e:
                logger.error(f"Completion callback failed: {e}")
    
    async def _monitor_progress(self, stream_id: str, context: ExtractionContext):
        """Monitor and report progress for streaming operations."""
        
        while True:
            try:
                await asyncio.sleep(self.config.progress_update_interval)
                
                # Calculate overall progress
                total_pipelines = len([p for p in self._pipeline_progress.keys() if p.startswith(stream_id)])
                if total_pipelines == 0:
                    break
                
                completed = len([
                    p for p in self._pipeline_progress.values()
                    if p.pipeline_id.startswith(stream_id) and 
                    p.status in [StreamStatus.COMPLETED, StreamStatus.FAILED, StreamStatus.CANCELLED]
                ])
                
                progress_percentage = (completed / total_pipelines) * 100
                
                # Estimate completion time
                running_pipelines = [
                    p for p in self._pipeline_progress.values()
                    if p.pipeline_id.startswith(stream_id) and p.status == StreamStatus.RUNNING
                ]
                
                if running_pipelines:
                    avg_duration = self._calculate_average_duration(stream_id)
                    if avg_duration > 0:
                        estimated_remaining = avg_duration * len(running_pipelines)
                        estimated_completion = datetime.utcnow() + timedelta(seconds=estimated_remaining)
                        
                        for pipeline in running_pipelines:
                            pipeline.estimated_completion = estimated_completion
                
                logger.debug(
                    f"Stream {stream_id} progress: {progress_percentage:.1f}% "
                    f"({completed}/{total_pipelines} pipelines)"
                )
                
                # Break if all pipelines are done
                if completed >= total_pipelines:
                    break
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Progress monitoring error: {e}")
    
    def _calculate_average_duration(self, stream_id: str) -> float:
        """Calculate average duration for completed pipelines in a stream."""
        completed_pipelines = [
            p for p in self._pipeline_progress.values()
            if (p.pipeline_id.startswith(stream_id) and 
                p.status == StreamStatus.COMPLETED and 
                p.completion_time is not None)
        ]
        
        if not completed_pipelines:
            return 0.0
        
        durations = [
            (p.completion_time - p.start_time).total_seconds()
            for p in completed_pipelines
        ]
        
        return sum(durations) / len(durations)
    
    def _generate_stream_id(self) -> str:
        """Generate unique stream identifier."""
        self._stream_counter += 1
        return f"stream_{int(time.time() * 1000)}_{self._stream_counter}"
    
    async def _execute_pipeline_with_coordination(
        self,
        pipeline: BasePipeline,
        pipeline_id: str,
        context: ExtractionContext
    ) -> tuple[str, List[FieldResult]]:
        """
        Execute a single pipeline with coordination and monitoring.
        
        Args:
            pipeline: Pipeline to execute
            pipeline_id: Unique pipeline identifier
            context: Extraction context
            
        Returns:
            Tuple of (pipeline_id, results)
        """
        progress = self._pipeline_progress[pipeline_id]
        
        try:
            logger.debug(f"Starting coordinated execution of pipeline {pipeline_id}")
            
            # Update status
            progress.status = StreamStatus.RUNNING
            
            # Execute with timeout
            results = await asyncio.wait_for(
                pipeline.execute(),
                timeout=self.config.pipeline_timeout
            )
            
            logger.debug(
                f"Pipeline {pipeline_id} completed with {len(results)} results"
            )
            
            return pipeline_id, results
            
        except asyncio.TimeoutError:
            logger.error(f"Pipeline {pipeline_id} timed out after {self.config.pipeline_timeout}s")
            progress.status = StreamStatus.FAILED
            progress.error_message = f"Timeout after {self.config.pipeline_timeout}s"
            return pipeline_id, []
            
        except Exception as e:
            logger.error(f"Pipeline {pipeline_id} failed: {str(e)}")
            progress.status = StreamStatus.FAILED
            progress.error_message = str(e)
            return pipeline_id, []
    
    # Additional coordination methods
    
    def add_completion_callback(self, callback: Callable):
        """Add a callback to be executed when streaming completes."""
        self._completion_callbacks.append(callback)
    
    def remove_completion_callback(self, callback: Callable):
        """Remove a completion callback."""
        if callback in self._completion_callbacks:
            self._completion_callbacks.remove(callback)
    
    def get_stream_progress(self, stream_id: str) -> Dict[str, PipelineProgress]:
        """Get progress for all pipelines in a stream."""
        return {
            pid: progress for pid, progress in self._pipeline_progress.items()
            if pid.startswith(stream_id)
        }
    
    def get_all_progress(self) -> Dict[str, PipelineProgress]:
        """Get progress for all active pipelines."""
        return self._pipeline_progress.copy()
    
    def get_coordination_metrics(self) -> StreamCoordinationMetrics:
        """Get coordination performance metrics."""
        return self._metrics.model_copy()
    
    async def cancel_stream(self, stream_id: str) -> int:
        """Cancel all pipelines in a stream."""
        cancelled_count = 0
        
        # Find and cancel tasks for this stream
        for pipeline_id, progress in list(self._pipeline_progress.items()):
            if pipeline_id.startswith(stream_id) and progress.status == StreamStatus.RUNNING:
                progress.status = StreamStatus.CANCELLED
                progress.completion_time = datetime.utcnow()
                cancelled_count += 1
        
        logger.info(f"Cancelled {cancelled_count} pipelines in stream {stream_id}")
        return cancelled_count
    
    def is_stream_active(self, stream_id: str) -> bool:
        """Check if any pipelines in a stream are still active."""
        active_statuses = {StreamStatus.INITIALIZING, StreamStatus.RUNNING}
        
        return any(
            progress.status in active_statuses
            for pipeline_id, progress in self._pipeline_progress.items()
            if pipeline_id.startswith(stream_id)
        )
    
    def get_active_stream_count(self) -> int:
        """Get the number of active streams."""
        active_streams = set()
        active_statuses = {StreamStatus.INITIALIZING, StreamStatus.RUNNING}
        
        for pipeline_id, progress in self._pipeline_progress.items():
            if progress.status in active_statuses:
                # Extract stream ID from pipeline ID
                stream_id = "_".join(pipeline_id.split("_")[:2])
                active_streams.add(stream_id)
        
        return len(active_streams)
    
    async def wait_for_completion(
        self,
        stream_id: str,
        timeout: Optional[float] = None
    ) -> bool:
        """Wait for all pipelines in a stream to complete."""
        
        start_time = time.time()
        
        while self.is_stream_active(stream_id):
            if timeout and (time.time() - start_time) > timeout:
                return False
            
            await asyncio.sleep(0.1)
        
        return True
    
    def get_stream_status_summary(self, stream_id: str) -> Dict[str, int]:
        """Get a summary of pipeline statuses for a stream."""
        status_counts = {}
        
        for pipeline_id, progress in self._pipeline_progress.items():
            if pipeline_id.startswith(stream_id):
                status = progress.status.value
                status_counts[status] = status_counts.get(status, 0) + 1
        
        return status_counts
    
    def reset_metrics(self):
        """Reset coordination metrics."""
        self._metrics = StreamCoordinationMetrics()
    
    async def shutdown(self):
        """Shutdown the stream manager and cancel all active operations."""
        logger.info("Shutting down stream manager")
        
        # Cancel all active streams
        active_streams = set()
        for pipeline_id in self._pipeline_progress.keys():
            stream_id = "_".join(pipeline_id.split("_")[:2])
            active_streams.add(stream_id)
        
        for stream_id in active_streams:
            await self.cancel_stream(stream_id)
        
        # Clear all data
        self._pipeline_progress.clear()
        self._active_streams.clear()
        self._completion_callbacks.clear()
        
        logger.info("Stream manager shutdown complete")