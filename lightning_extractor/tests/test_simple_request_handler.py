"""
Tests for SimpleRequestHandler class.

Tests the request handling, mode selection integration, and basic processing flow.
"""

import pytest
import asyncio
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch
from pathlib import Path

from lightning_extractor.core import (
    SimpleRequestHandler,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    ProcessingMode,
    ProcessingModeSelector,
    ValidationError,
    ProcessingError
)


class TestSimpleRequestHandler:
    """Test cases for SimpleRequestHandler."""
    
    @pytest.fixture
    def sample_desired_output(self):
        """Sample desired output schema for testing."""
        return DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User name", data_type="string"),
                "age": FieldSpec(description="User age", data_type="integer")
            },
            optional_fields={
                "email": FieldSpec(description="User email", data_type="string")
            },
            derived_fields={
                "age_category": DerivedFieldSpec(
                    description="Age category",
                    calculation="'adult' if age >= 18 else 'minor'",
                    source_fields=["age"],
                    data_type="string"
                )
            }
        )
    
    @pytest.fixture
    def sample_request(self, sample_desired_output):
        """Sample extraction request for testing."""
        return SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=sample_desired_output,
            user_id="test_user_123",
            sector="healthcare",
            session_id="session_456",
            source_type="api",
            event_id="event_789",
            datetime_utc=datetime.utcnow(),
            org_id="org_001"
        )
    
    @pytest.fixture
    def mock_mode_selector(self):
        """Mock ProcessingModeSelector for testing."""
        mock_selector = Mock(spec=ProcessingModeSelector)
        mock_selector.select_mode.return_value = ProcessingMode.USER_ISOLATED
        mock_selector.get_processing_strategy.return_value = {
            "data_path": Path("/test/data/path"),
            "isolation_enabled": True,
            "user_filtering": True,
            "cache_key_prefix": "user_test_user_123",
            "description": "User-specific data processing with complete isolation"
        }
        mock_selector.validate_mode_requirements.return_value = True
        mock_selector.get_mode_description.return_value = "Test mode description"
        return mock_selector
    
    @pytest.fixture
    def handler(self, mock_mode_selector):
        """SimpleRequestHandler instance for testing."""
        return SimpleRequestHandler(
            mode_selector=mock_mode_selector,
            base_data_path="test_data",
            client_id="test_client",
            resource_id="test_resource"
        )
    
    def test_initialization(self):
        """Test SimpleRequestHandler initialization."""
        handler = SimpleRequestHandler(
            base_data_path="test_data",
            client_id="test_client",
            resource_id="test_resource"
        )
        
        assert handler.base_data_path == "test_data"
        assert handler.client_id == "test_client"
        assert handler.resource_id == "test_resource"
        assert handler.mode_selector is not None
        assert isinstance(handler.mode_selector, ProcessingModeSelector)
    
    def test_initialization_with_custom_mode_selector(self, mock_mode_selector):
        """Test initialization with custom mode selector."""
        handler = SimpleRequestHandler(mode_selector=mock_mode_selector)
        
        assert handler.mode_selector is mock_mode_selector
    
    @pytest.mark.asyncio
    async def test_process_request_success(self, handler, sample_request, mock_mode_selector):
        """Test successful request processing."""
        results = []
        async for result in handler.process_request(sample_request):
            results.append(result)
        
        # Should have multiple results (processing stages + final)
        assert len(results) > 1
        
        # Check that mode selector was called
        mock_mode_selector.select_mode.assert_called_once_with(sample_request)
        mock_mode_selector.get_processing_strategy.assert_called_once()
        
        # Check first result (initial processing)
        first_result = results[0]
        assert first_result.status == "processing"
        assert first_result.is_final is False
        assert first_result.processing_mode == ProcessingMode.USER_ISOLATED
        assert first_result.user_id == "test_user_123"
        assert first_result.session_id == "session_456"
        
        # Check final result
        final_result = results[-1]
        assert final_result.status == "complete"
        assert final_result.is_final is True
        assert final_result.quality_score > 0
    
    @pytest.mark.asyncio
    async def test_process_request_without_user_id(self, handler, sample_desired_output, mock_mode_selector):
        """Test processing request without user_id."""
        mock_mode_selector.select_mode.return_value = ProcessingMode.GENERAL
        mock_mode_selector.get_processing_strategy.return_value = {
            "data_path": Path("/test/general/path"),
            "isolation_enabled": False,
            "user_filtering": False,
            "cache_key_prefix": "general",
            "description": "Comprehensive processing of all available data"
        }
        
        request = SimpleExtractionRequest(
            extraction_intent="knowledge_graph",
            desired_output=sample_desired_output
        )
        
        results = []
        async for result in handler.process_request(request):
            results.append(result)
        
        assert len(results) > 1
        
        # Check that general mode was selected
        final_result = results[-1]
        assert final_result.processing_mode == ProcessingMode.GENERAL
        assert final_result.user_id is None
    
    @pytest.mark.asyncio
    async def test_validation_error_no_required_fields(self, handler, mock_mode_selector):
        """Test validation error when no required fields are specified."""
        invalid_request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=DesiredOutputSchema(
                required_fields={},  # Empty required fields
                optional_fields={
                    "email": FieldSpec(description="User email", data_type="string")
                }
            )
        )
        
        results = []
        with pytest.raises(ProcessingError):
            async for result in handler.process_request(invalid_request):
                results.append(result)
        
        # Should have yielded an error result
        assert len(results) == 1
        error_result = results[0]
        assert error_result.status == "failed"
        assert "error" in error_result.data
    
    @pytest.mark.asyncio
    async def test_validation_error_invalid_intent(self, handler, sample_desired_output):
        """Test validation error for invalid extraction intent."""
        # Pydantic validation will catch this before our custom validation
        with pytest.raises(Exception):  # Could be ValidationError from Pydantic
            invalid_request = SimpleExtractionRequest(
                extraction_intent="invalid_intent",
                desired_output=sample_desired_output
            )
    
    @pytest.mark.asyncio
    async def test_validation_error_invalid_sector(self, handler, sample_desired_output):
        """Test validation error for invalid sector."""
        # Pydantic validation will catch this before our custom validation
        with pytest.raises(Exception):  # Could be ValidationError from Pydantic
            invalid_request = SimpleExtractionRequest(
                extraction_intent="persona",
                desired_output=sample_desired_output,
                sector="invalid_sector"
            )
    
    def test_extract_quality_requirements(self, handler, sample_request):
        """Test quality requirements extraction."""
        quality_req = handler._extract_quality_requirements(sample_request)
        
        assert quality_req.required_fields == ["name", "age"]
        assert quality_req.optional_fields == ["email"]
        assert quality_req.minimum_score == 0.8
        assert quality_req.max_retry_attempts == 3
    
    def test_generate_request_id(self, handler):
        """Test request ID generation."""
        request_id = handler._generate_request_id()
        
        assert isinstance(request_id, str)
        assert len(request_id) > 0
        
        # Should generate unique IDs
        another_id = handler._generate_request_id()
        assert request_id != another_id
    
    def test_get_supported_intents(self, handler):
        """Test getting supported extraction intents."""
        intents = handler.get_supported_intents()
        
        expected_intents = ['persona', 'knowledge_graph', 'financial', 'document_rag', 'custom']
        assert intents == expected_intents
    
    def test_get_supported_sectors(self, handler):
        """Test getting supported sectors."""
        sectors = handler.get_supported_sectors()
        
        expected_sectors = ['banking', 'healthcare', 'finance', 'education', 'retail', 'technology', 'general']
        assert sectors == expected_sectors
    
    def test_validate_mode_compatibility(self, handler, sample_request, mock_mode_selector):
        """Test mode compatibility validation."""
        mock_mode_selector.validate_mode_requirements.return_value = True
        
        is_compatible = handler.validate_mode_compatibility(sample_request, ProcessingMode.USER_ISOLATED)
        
        assert is_compatible is True
        mock_mode_selector.validate_mode_requirements.assert_called_once_with(
            ProcessingMode.USER_ISOLATED, sample_request
        )
    
    def test_get_processing_info(self, handler, sample_request, mock_mode_selector):
        """Test getting processing information."""
        info = handler.get_processing_info(sample_request)
        
        assert info["selected_mode"] == ProcessingMode.USER_ISOLATED.value
        assert "mode_description" in info
        assert "strategy" in info
        assert "data_path" in info
        assert info["user_filtering"] is True
        assert info["isolation_enabled"] is True
        
        mock_mode_selector.select_mode.assert_called_once_with(sample_request)
        mock_mode_selector.get_processing_strategy.assert_called_once()
        mock_mode_selector.get_mode_description.assert_called_once()
    
    def test_get_processing_info_error_handling(self, handler, sample_request, mock_mode_selector):
        """Test error handling in get_processing_info."""
        mock_mode_selector.select_mode.side_effect = Exception("Test error")
        
        info = handler.get_processing_info(sample_request)
        
        assert "error" in info
        assert info["selected_mode"] == "unknown"
        assert "Test error" in info["error"]
    
    @pytest.mark.asyncio
    async def test_process_with_mode_error_handling(self, handler, sample_request, mock_mode_selector):
        """Test error handling during processing."""
        # Make get_processing_strategy raise an exception
        mock_mode_selector.get_processing_strategy.side_effect = Exception("Strategy error")
        
        results = []
        with pytest.raises(ProcessingError):
            async for result in handler.process_request(sample_request):
                results.append(result)
        
        # Should have at least one result (the error result)
        assert len(results) >= 1
        
        # Check that error result was yielded
        error_result = results[-1]
        assert error_result.status == "failed"
        assert "error" in error_result.data
    
    def test_create_processing_context(self, handler, sample_request):
        """Test processing context creation."""
        context = handler._create_processing_context(sample_request, ProcessingMode.USER_ISOLATED)
        
        assert context.extraction_intent == "persona"
        assert context.user_id == "test_user_123"
        assert context.sector == "healthcare"
        assert context.processing_mode == ProcessingMode.USER_ISOLATED
        assert context.session_id == "session_456"
        assert context.source_type == "api"
        assert context.event_id == "event_789"
        assert context.org_id == "org_001"
        assert context.request_id is not None
        assert len(context.request_id) > 0
        
        # Check quality requirements
        assert context.quality_requirements.required_fields == ["name", "age"]
        assert context.quality_requirements.optional_fields == ["email"]


if __name__ == "__main__":
    pytest.main([__file__])