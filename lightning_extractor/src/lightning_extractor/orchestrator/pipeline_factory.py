"""
Pipeline Factory for the Lightning Data Extractor System.

Creates appropriate extraction pipelines based on context and data sources.
This is a placeholder implementation that will be expanded in future tasks.
"""

import logging
from typing import List, Any, Dict
from abc import ABC, abstractmethod

from ..core.models import ExtractionContext, DataSources, FieldResult

logger = logging.getLogger(__name__)


class BasePipeline(ABC):
    """Base class for extraction pipelines."""
    
    def __init__(self, context: ExtractionContext):
        self.context = context
        self.sources = []
    
    @abstractmethod
    async def execute(self) -> List[FieldResult]:
        """Execute the pipeline and return field results."""
        pass


class MockPipeline(BasePipeline):
    """Mock pipeline for testing and placeholder functionality."""
    
    def __init__(self, context: ExtractionContext, source_type: str):
        super().__init__(context)
        self.source_type = source_type
        self.sources = [f"mock_{source_type}_source"]
    
    async def execute(self) -> List[FieldResult]:
        """Mock execution that returns placeholder results."""
        results = []
        
        # Generate mock results based on output schema
        for field_name, field_spec in self.context.output_schema.items():
            result = FieldResult(
                field_name=field_name,
                data=f"mock_data_for_{field_name}",
                confidence=0.8,
                source=f"mock_{self.source_type}",
                execution_time=0.1,
                metadata={"pipeline_type": self.source_type}
            )
            results.append(result)
        
        logger.info(
            f"Mock pipeline '{self.source_type}' generated {len(results)} results"
        )
        
        return results


class PipelineFactory:
    """
    Factory for creating extraction pipelines based on context and data sources.
    
    This is a placeholder implementation that creates mock pipelines.
    Future tasks will implement specific pipeline types for:
    - Structured data processing
    - Unstructured document processing  
    - Chat data processing
    """
    
    def __init__(self):
        """Initialize pipeline factory."""
        pass
    
    async def create_pipelines(
        self,
        context: ExtractionContext,
        data_sources: DataSources
    ) -> List[BasePipeline]:
        """
        Create appropriate pipelines based on context and data sources.
        
        Args:
            context: Extraction context with intent and configuration
            data_sources: Available data sources
            
        Returns:
            List of configured pipelines
        """
        pipelines = []
        
        logger.info(
            f"Creating pipelines for intent '{context.intent}' and sector '{context.sector}'"
        )
        
        # Create pipelines for structured sources
        if data_sources.structured_sources:
            pipeline = MockPipeline(context, "structured")
            pipelines.append(pipeline)
            logger.info(f"Created structured pipeline for {len(data_sources.structured_sources)} sources")
        
        # Create pipelines for unstructured sources
        if data_sources.unstructured_sources:
            pipeline = MockPipeline(context, "unstructured")
            pipelines.append(pipeline)
            logger.info(f"Created unstructured pipeline for {len(data_sources.unstructured_sources)} sources")
        
        # Create pipelines for chat sources
        if data_sources.chat_sources:
            pipeline = MockPipeline(context, "chat")
            pipelines.append(pipeline)
            logger.info(f"Created chat pipeline for {len(data_sources.chat_sources)} sources")
        
        if not pipelines:
            logger.warning("No pipelines created - no data sources provided")
        
        return pipelines