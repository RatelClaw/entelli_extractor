"""
Integration tests for FastAPI gateway implementation.

Tests the overall structure and integration of API components.
"""

import pytest
import os
from unittest.mock import patch


@patch.dict(os.environ, {
    'SECRET_KEY': 'test-secret-key-that-is-long-enough-for-validation-requirements',
    'OPENROUTER_API_KEY': 'test-openrouter-key'
})
def test_api_structure():
    """Test that the API structure is properly implemented."""
    
    # Test that all required modules exist
    import lightning_extractor.api.models
    import lightning_extractor.api.auth
    import lightning_extractor.api.streaming
    
    # Test that key classes can be imported
    from lightning_extractor.api.models import (
        APIResponse,
        StreamingEventAPI,
        WebSocketMessage
    )
    
    from lightning_extractor.api.auth import (
        AuthenticationError,
        APIKeyManager
    )
    
    from lightning_extractor.api.streaming import (
        SSEStreamHandler,
        WebSocketManager,
        StreamingCoordinator
    )
    
    # Test basic functionality
    response = APIResponse(success=True, message="Test")
    assert response.success is True
    
    event = StreamingEventAPI(event="test", data={"key": "value"})
    sse_format = event.to_sse_format()
    assert "event: test" in sse_format
    
    sse_handler = SSEStreamHandler()
    stream_id = sse_handler.create_stream_id()
    assert stream_id.startswith("stream_")
    
    ws_manager = WebSocketManager()
    assert ws_manager.active_connections == {}
    
    coordinator = StreamingCoordinator()
    assert coordinator.sse_handler is not None
    assert coordinator.websocket_manager is not None


def test_endpoint_structure():
    """Test that the expected API endpoints are defined."""
    
    # This test verifies the structure without actually starting the server
    # We check that the app creation function exists and has the right structure
    
    from lightning_extractor.api import create_app
    
    # Test that create_app function exists
    assert callable(create_app)
    
    # Test that we can import the app module
    import lightning_extractor.api.app
    assert hasattr(lightning_extractor.api.app, 'create_app')


def test_authentication_structure():
    """Test authentication components structure."""
    
    from lightning_extractor.api.auth import (
        APIKeyManager,
        JWTManager,
        verify_api_key,
        get_api_key_manager
    )
    
    # Test that authentication classes exist
    assert APIKeyManager is not None
    assert JWTManager is not None
    
    # Test that verification functions exist
    assert callable(verify_api_key)
    assert callable(get_api_key_manager)
    
    # Test basic API key manager functionality
    api_manager = APIKeyManager()
    assert api_manager._static_keys is not None
    assert "dev-key-12345" in api_manager._static_keys


def test_middleware_structure():
    """Test middleware components structure."""
    
    # Test that middleware module exists and has expected components
    import lightning_extractor.api.middleware
    
    # Test that setup function exists
    assert hasattr(lightning_extractor.api.middleware, 'setup_middleware')
    
    # Test that middleware classes are defined
    module = lightning_extractor.api.middleware
    assert hasattr(module, 'SecurityHeadersMiddleware')
    assert hasattr(module, 'RequestLoggingMiddleware')
    assert hasattr(module, 'RateLimitMiddleware')
    assert hasattr(module, 'InputValidationMiddleware')


def test_streaming_integration():
    """Test streaming components integration."""
    
    from lightning_extractor.api.streaming import get_streaming_coordinator
    
    # Test that global coordinator works
    coordinator1 = get_streaming_coordinator()
    coordinator2 = get_streaming_coordinator()
    
    # Should return the same instance (singleton pattern)
    assert coordinator1 is coordinator2
    
    # Test coordinator has all required components
    assert hasattr(coordinator1, 'sse_handler')
    assert hasattr(coordinator1, 'websocket_manager')
    assert hasattr(coordinator1, 'active_extractions')
    
    # Test streaming status functionality
    status = coordinator1.get_streaming_status()
    assert 'active_extractions' in status
    assert 'sse_streams' in status
    assert 'websocket_connections' in status


@patch.dict(os.environ, {
    'SECRET_KEY': 'test-secret-key-that-is-long-enough-for-validation-requirements',
    'OPENROUTER_API_KEY': 'test-openrouter-key'
})
def test_configuration_integration():
    """Test that configuration works with API components."""
    
    from lightning_extractor.core.config import get_settings
    from lightning_extractor.api.auth import JWTManager
    
    # Test settings work
    settings = get_settings()
    assert settings.secret_key == 'test-secret-key-that-is-long-enough-for-validation-requirements'
    
    # Test JWT manager can use settings
    jwt_manager = JWTManager()
    assert jwt_manager.settings.secret_key == settings.secret_key
    assert jwt_manager.algorithm == "HS256"


def test_model_validation():
    """Test that API models have proper validation."""
    
    from lightning_extractor.api.models import ExtractionRequestAPI
    from lightning_extractor.core.models import DataSources, StructuredSource
    
    # Test that validation works for API models
    with pytest.raises(Exception):  # Should raise validation error
        ExtractionRequestAPI()  # Missing required fields
    
    # Test valid model creation
    valid_request = ExtractionRequestAPI(
        extraction_intent="persona",
        target_sector="finance",
        desired_output_schema={"age": "integer"},
        data_sources=DataSources(
            structured_sources=[
                StructuredSource(
                    source_id="test",
                    source_type="csv",
                    file_path="/test.csv"
                )
            ]
        )
    )
    
    assert valid_request.extraction_intent == "persona"
    assert valid_request.target_sector == "finance"
    assert len(valid_request.data_sources.structured_sources) == 1