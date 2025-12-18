"""
Basic tests for FastAPI gateway endpoints.

Tests the core API functionality without external dependencies.
"""

import pytest
import os
from unittest.mock import Mock, patch


def test_api_models_basic():
    """Test that basic API models work."""
    # Test without importing the full app
    from lightning_extractor.api.models import APIResponse
    from datetime import datetime
    
    # Test basic model creation
    response = APIResponse(
        success=True,
        message="Test message"
    )
    
    assert response.success is True
    assert response.message == "Test message"
    assert isinstance(response.timestamp, datetime)


def test_streaming_models():
    """Test streaming-related models."""
    from lightning_extractor.api.models import StreamingEventAPI, WebSocketMessage
    from datetime import datetime
    
    # Test StreamingEventAPI
    event = StreamingEventAPI(
        event="test",
        data={"message": "hello"},
        id="123"
    )
    
    sse_format = event.to_sse_format()
    assert "event: test" in sse_format
    assert "data:" in sse_format
    
    # Test WebSocketMessage
    message = WebSocketMessage(
        type="progress",
        request_id="test-123",
        data={"progress": 0.5}
    )
    
    assert message.type == "progress"
    assert message.request_id == "test-123"


def test_auth_module_import():
    """Test that auth module can be imported."""
    from lightning_extractor.api.auth import (
        AuthenticationError,
        RateLimitExceeded,
        APIKeyManager
    )
    
    # Test exception classes
    auth_error = AuthenticationError("Test error")
    assert str(auth_error) == "Test error"
    
    rate_error = RateLimitExceeded("Rate limit exceeded")
    assert str(rate_error) == "Rate limit exceeded"


def test_middleware_exists():
    """Test that middleware module exists."""
    # Just test that the module can be found
    import lightning_extractor.api.middleware
    assert lightning_extractor.api.middleware is not None


def test_streaming_basic():
    """Test basic streaming functionality."""
    # Test without importing FastAPI dependencies
    from lightning_extractor.api.streaming import SSEStreamHandler
    
    # Test SSE handler
    sse_handler = SSEStreamHandler()
    stream_id = sse_handler.create_stream_id()
    assert stream_id.startswith("stream_")
    
    # Test active streams tracking
    assert isinstance(sse_handler.active_streams, dict)


@patch.dict(os.environ, {
    'SECRET_KEY': 'test-secret-key-that-is-long-enough-for-validation-requirements',
    'OPENROUTER_API_KEY': 'test-openrouter-key'
})
def test_config_loading():
    """Test configuration loading."""
    from lightning_extractor.core.config import get_settings
    
    settings = get_settings()
    assert settings.app_name == "Lightning Data Extractor"
    assert settings.secret_key == 'test-secret-key-that-is-long-enough-for-validation-requirements'


def test_core_models():
    """Test core data models."""
    from lightning_extractor.core.models import (
        ExtractionIntent,
        TargetSector,
        PerformanceRequirements,
        StructuredSource,
        UnstructuredSource,
        DataSources,
        ExtractionRequest
    )
    
    # Test enums
    assert ExtractionIntent.PERSONA == "persona"
    assert TargetSector.FINANCE == "finance"
    
    # Test performance requirements
    perf = PerformanceRequirements()
    assert perf.max_processing_time == 10
    assert perf.streaming_enabled is True
    
    # Test data sources
    structured = StructuredSource(
        source_id="test",
        source_type="csv",
        file_path="/test.csv"
    )
    assert structured.source_id == "test"
    
    data_sources = DataSources(structured_sources=[structured])
    assert len(data_sources.structured_sources) == 1


def test_validation_models():
    """Test validation and result models."""
    from lightning_extractor.core.models import (
        ValidationResult,
        FieldResult,
        SynthesisResult,
        ExtractionResult
    )
    
    # Test validation result
    validation = ValidationResult(
        is_complete=True,
        quality_score=0.9,
        missing_required_fields=[],
        populated_optional_fields=["optional_field"],
        quality_issues=[],
        confidence_threshold_met=True
    )
    assert validation.is_complete is True
    assert validation.quality_score == 0.9
    
    # Test field result
    field_result = FieldResult(
        field_name="test_field",
        data="test_value",
        confidence=0.8,
        source="test_source"
    )
    assert field_result.field_name == "test_field"
    assert field_result.confidence == 0.8