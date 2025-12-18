"""
Tests for the Request Orchestrator implementation.

Tests the core orchestration functionality including unique ID generation,
intent analysis, and streaming result processing.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from lightning_extractor.core.models import (
    ExtractionRequest,
    ExtractionIntent,
    TargetSector,
    DataSources,
    StructuredSource,
    SourceType,
    PerformanceRequirements
)
from lightning_extractor.orchestrator.request_orchestrator import RequestOrchestratorImpl
from lightning_extractor.orchestrator.intent_analyzer import IntentAnalyzer
from lightning_extractor.orchestrator.pipeline_factory import PipelineFactory
from lightning_extractor.orchestrator.stream_manager import StreamManager


class TestRequestOrchestrator:
    """Test cases for RequestOrchestratorImpl."""
    
    @pytest.fixture
    def mock_intent_analyzer(self):
        """Create mock intent analyzer."""
        analyzer = Mock(spec=IntentAnalyzer)
        analyzer.analyze = AsyncMock()
        return analyzer
    
    @pytest.fixture
    def mock_pipeline_factory(self):
        """Create mock pipeline factory."""
        factory = Mock(spec=PipelineFactory)
        factory.create_pipelines = AsyncMock()
        return factory
    
    @pytest.fixture
    def mock_stream_manager(self):
        """Create mock stream manager."""
        manager = Mock(spec=StreamManager)
        manager.execute_parallel = AsyncMock()
        return manager
    
    @pytest.fixture
    def orchestrator(self, mock_intent_analyzer, mock_pipeline_factory, mock_stream_manager):
        """Create orchestrator with mocked dependencies."""
        return RequestOrchestratorImpl(
            intent_analyzer=mock_intent_analyzer,
            pipeline_factory=mock_pipeline_factory,
            stream_manager=mock_stream_manager
        )
    
    @pytest.fixture
    def sample_request(self):
        """Create sample extraction request."""
        return ExtractionRequest(
            extraction_intent=ExtractionIntent.PERSONA,
            target_sector=TargetSector.HEALTHCARE,
            desired_output_schema={"name": "string", "age": "integer"},
            data_sources=DataSources(
                structured_sources=[
                    StructuredSource(
                        source_id="test_csv",
                        source_type=SourceType.CSV,
                        file_path="/test/data.csv"
                    )
                ]
            )
        )
    
    def test_generate_unique_id(self, orchestrator):
        """Test unique ID generation."""
        # Generate multiple IDs
        ids = [orchestrator.generate_unique_id() for _ in range(100)]
        
        # All IDs should be unique
        assert len(set(ids)) == 100
        
        # IDs should contain timestamp and UUID components
        for id_str in ids:
            assert "-" in id_str
            parts = id_str.split("-")
            assert len(parts) >= 2
            # First part should be timestamp (numeric)
            assert parts[0].isdigit()
            # Second part should be hex (UUID component)
            assert all(c in "0123456789abcdef" for c in parts[1])
    
    def test_generate_unique_id_format(self, orchestrator):
        """Test unique ID format consistency."""
        id_str = orchestrator.generate_unique_id()
        
        # Should match expected format: timestamp-uuid_hex
        parts = id_str.split("-")
        assert len(parts) == 2
        
        # Timestamp part should be reasonable length (13 digits for milliseconds)
        timestamp_part = parts[0]
        assert len(timestamp_part) == 13
        assert timestamp_part.isdigit()
        
        # UUID part should be 8 hex characters
        uuid_part = parts[1]
        assert len(uuid_part) == 8
        assert all(c in "0123456789abcdef" for c in uuid_part)
    
    @pytest.mark.asyncio
    async def test_process_request_generates_id_when_missing(
        self, orchestrator, sample_request, mock_intent_analyzer, 
        mock_pipeline_factory, mock_stream_manager
    ):
        """Test that request ID is generated when not provided."""
        # Remove request ID
        sample_request.request_id = None
        
        # Mock dependencies
        from lightning_extractor.core.models import ExtractionContext
        mock_context = ExtractionContext(
            request_id="test-id",
            intent=sample_request.extraction_intent,
            sector=sample_request.target_sector,
            output_schema=sample_request.desired_output_schema,
            performance_requirements=sample_request.performance_requirements
        )
        mock_intent_analyzer.analyze.return_value = mock_context
        mock_pipeline_factory.create_pipelines.return_value = []
        
        async def mock_execute_parallel(pipelines, context):
            # Return empty async iterator
            return
            yield  # Make it an async generator
        
        mock_stream_manager.execute_parallel = mock_execute_parallel
        
        # Process request
        results = []
        async for result in orchestrator.process_request(sample_request):
            results.append(result)
        
        # Should have generated an ID
        assert sample_request.request_id is not None
        assert len(sample_request.request_id) > 0
        
        # ID should follow expected format
        assert "-" in sample_request.request_id
    
    @pytest.mark.asyncio
    async def test_process_request_preserves_existing_id(
        self, orchestrator, sample_request, mock_intent_analyzer,
        mock_pipeline_factory, mock_stream_manager
    ):
        """Test that existing request ID is preserved."""
        original_id = "existing-request-id"
        sample_request.request_id = original_id
        
        # Mock dependencies
        from lightning_extractor.core.models import ExtractionContext
        mock_context = ExtractionContext(
            request_id=original_id,
            intent=sample_request.extraction_intent,
            sector=sample_request.target_sector,
            output_schema=sample_request.desired_output_schema,
            performance_requirements=sample_request.performance_requirements
        )
        mock_intent_analyzer.analyze.return_value = mock_context
        mock_pipeline_factory.create_pipelines.return_value = []
        
        async def mock_execute_parallel(pipelines, context):
            return
            yield
        
        mock_stream_manager.execute_parallel = mock_execute_parallel
        
        # Process request
        results = []
        async for result in orchestrator.process_request(sample_request):
            results.append(result)
        
        # Should preserve original ID
        assert sample_request.request_id == original_id
    
    @pytest.mark.asyncio
    async def test_process_request_calls_intent_analyzer(
        self, orchestrator, sample_request, mock_intent_analyzer,
        mock_pipeline_factory, mock_stream_manager
    ):
        """Test that intent analyzer is called with correct parameters."""
        # Mock dependencies
        from lightning_extractor.core.models import ExtractionContext
        mock_context = ExtractionContext(
            request_id="test-id",
            intent=sample_request.extraction_intent,
            sector=sample_request.target_sector,
            output_schema=sample_request.desired_output_schema,
            performance_requirements=sample_request.performance_requirements
        )
        mock_intent_analyzer.analyze.return_value = mock_context
        mock_pipeline_factory.create_pipelines.return_value = []
        
        async def mock_execute_parallel(pipelines, context):
            return
            yield
        
        mock_stream_manager.execute_parallel = mock_execute_parallel
        
        # Process request
        results = []
        async for result in orchestrator.process_request(sample_request):
            results.append(result)
        
        # Verify intent analyzer was called
        mock_intent_analyzer.analyze.assert_called_once()
        call_args = mock_intent_analyzer.analyze.call_args
        
        assert call_args.kwargs["intent"] == sample_request.extraction_intent
        assert call_args.kwargs["sector"] == sample_request.target_sector
        assert call_args.kwargs["output_schema"] == sample_request.desired_output_schema
    
    def test_get_active_requests(self, orchestrator):
        """Test getting active requests information."""
        # Initially should be empty
        active = orchestrator.get_active_requests()
        assert isinstance(active, dict)
        assert len(active) == 0
    
    def test_get_request_status_nonexistent(self, orchestrator):
        """Test getting status for non-existent request."""
        status = orchestrator.get_request_status("nonexistent-id")
        assert status == {}


class TestRequestOrchestratorIntegration:
    """Integration tests with real dependencies."""
    
    @pytest.fixture
    def real_orchestrator(self):
        """Create orchestrator with real dependencies."""
        intent_analyzer = IntentAnalyzer()
        pipeline_factory = PipelineFactory()
        stream_manager = StreamManager()
        
        return RequestOrchestratorImpl(
            intent_analyzer=intent_analyzer,
            pipeline_factory=pipeline_factory,
            stream_manager=stream_manager
        )
    
    @pytest.fixture
    def sample_request(self):
        """Create sample extraction request."""
        return ExtractionRequest(
            extraction_intent=ExtractionIntent.PERSONA,
            target_sector=TargetSector.HEALTHCARE,
            desired_output_schema={"name": "string", "age": "integer"},
            data_sources=DataSources(
                structured_sources=[
                    StructuredSource(
                        source_id="test_csv",
                        source_type=SourceType.CSV,
                        file_path="/test/data.csv"
                    )
                ]
            )
        )
    
    @pytest.mark.asyncio
    async def test_end_to_end_processing(self, real_orchestrator, sample_request):
        """Test end-to-end request processing with real components."""
        results = []
        
        # Process request
        async for result in real_orchestrator.process_request(sample_request):
            results.append(result)
        
        # Should have at least one result
        assert len(results) > 0
        
        # Final result should be complete
        final_result = results[-1]
        assert final_result.status in ["complete", "streaming"]
        assert final_result.request_id is not None
        assert isinstance(final_result.data, dict)
        assert isinstance(final_result.confidence, dict)
        assert final_result.execution_time >= 0
    
    @pytest.mark.asyncio
    async def test_intent_sector_compatibility_validation(self, real_orchestrator):
        """Test that incompatible intent-sector combinations are rejected."""
        # Create request with incompatible combination
        incompatible_request = ExtractionRequest(
            extraction_intent=ExtractionIntent.FINANCIAL_ANALYSIS,
            target_sector=TargetSector.EDUCATION,  # Not compatible
            desired_output_schema={"revenue": "float"},
            data_sources=DataSources(
                structured_sources=[
                    StructuredSource(
                        source_id="test_csv",
                        source_type=SourceType.CSV,
                        file_path="/test/data.csv"
                    )
                ]
            )
        )
        
        # Should raise ValueError for incompatible combination
        with pytest.raises((ValueError, RuntimeError)):
            results = []
            async for result in real_orchestrator.process_request(incompatible_request):
                results.append(result)