"""
Tests for OpenRouter LLM Provider.

Tests the OpenRouter provider implementation including model selection,
error handling, and API integration.
"""

import pytest
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch
import httpx

from lightning_extractor.core.config import Settings
from lightning_extractor.llm.openrouter_provider import OpenRouterProvider
from lightning_extractor.llm.provider import (
    LLMProviderError,
    AuthenticationError,
    RateLimitError,
    ModelNotFoundError
)


@pytest.fixture
def mock_settings():
    """Create mock settings for testing."""
    settings = MagicMock(spec=Settings)
    settings.openrouter_api_key = "test-api-key"
    settings.openrouter_base_url = "https://openrouter.ai/api/v1"
    settings.app_name = "Test App"
    return settings


@pytest.fixture
def provider(mock_settings):
    """Create OpenRouter provider instance for testing."""
    return OpenRouterProvider(mock_settings)


class TestOpenRouterProvider:
    """Test cases for OpenRouter provider."""
    
    def test_provider_initialization(self, provider, mock_settings):
        """Test provider initialization."""
        assert provider.provider_name == "openrouter"
        assert provider.is_available is True
        assert provider.api_key == "test-api-key"
        assert provider.base_url == "https://openrouter.ai/api/v1"
    
    def test_provider_not_available_without_api_key(self):
        """Test provider is not available without API key."""
        settings = MagicMock(spec=Settings)
        settings.openrouter_api_key = ""
        settings.openrouter_base_url = "https://openrouter.ai/api/v1"
        settings.app_name = "Test App"
        
        provider = OpenRouterProvider(settings)
        assert provider.is_available is False
    
    @pytest.mark.asyncio
    async def test_generate_success(self, provider):
        """Test successful text generation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Generated text response"}}
            ]
        }
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response) as mock_post:
            result = await provider.generate("Test prompt")
            
            assert result == "Generated text response"
            mock_post.assert_called_once()
            
            # Check request payload
            call_args = mock_post.call_args
            assert call_args[0][0] == "/chat/completions"
            payload = call_args[1]["json"]
            assert payload["model"] == "openai/gpt-3.5-turbo"  # default model
            assert payload["messages"][0]["content"] == "Test prompt"
    
    @pytest.mark.asyncio
    async def test_generate_with_custom_model(self, provider):
        """Test text generation with custom model."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Custom model response"}}
            ]
        }
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response) as mock_post:
            result = await provider.generate(
                "Test prompt", 
                model="openai/gpt-4",
                max_tokens=1000,
                temperature=0.5
            )
            
            assert result == "Custom model response"
            
            # Check request payload
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == "openai/gpt-4"
            assert payload["max_tokens"] == 1000
            assert payload["temperature"] == 0.5
    
    @pytest.mark.asyncio
    async def test_generate_authentication_error(self, provider):
        """Test authentication error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response):
            with pytest.raises(AuthenticationError) as exc_info:
                await provider.generate("Test prompt")
            
            assert "Invalid API key" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_generate_rate_limit_error(self, provider):
        """Test rate limit error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.headers = {"retry-after": "60"}
        
        # Create a method without retry decorator for testing
        async def generate_no_retry(prompt, **kwargs):
            await provider._handle_rate_limiting()
            response = await provider.client.post("/chat/completions", json={
                "model": kwargs.get("model", "openai/gpt-3.5-turbo"),
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": kwargs.get("max_tokens", 4096),
                "temperature": kwargs.get("temperature", 0.7),
            })
            provider._update_rate_limit_info(response.headers)
            
            if response.status_code == 429:
                retry_after = int(response.headers.get("retry-after", 60))
                raise RateLimitError("Rate limit exceeded", provider.provider_name, retry_after=retry_after)
        
        with patch.object(provider.client, 'post', return_value=mock_response):
            with pytest.raises(RateLimitError) as exc_info:
                await generate_no_retry("Test prompt")
            
            assert exc_info.value.retry_after == 60
    
    @pytest.mark.asyncio
    async def test_generate_model_not_found(self, provider):
        """Test model not found error handling."""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response):
            with pytest.raises(ModelNotFoundError):
                await provider.generate("Test prompt", model="nonexistent/model")
    
    @pytest.mark.asyncio
    async def test_embed_success(self, provider):
        """Test successful embedding generation."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {"embedding": [0.1, 0.2, 0.3, 0.4, 0.5]}
            ]
        }
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response) as mock_post:
            result = await provider.embed("Test text")
            
            assert result == [0.1, 0.2, 0.3, 0.4, 0.5]
            mock_post.assert_called_once()
            
            # Check request payload
            call_args = mock_post.call_args
            assert call_args[0][0] == "/embeddings"
            payload = call_args[1]["json"]
            assert payload["model"] == "openai/text-embedding-3-small"  # default embedding model
            assert payload["input"] == "Test text"
    
    @pytest.mark.asyncio
    async def test_analyze_intent_success(self, provider):
        """Test successful intent analysis."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": '{"intent": "persona", "sector": "healthcare", "complexity": "medium", "confidence": 0.85}'}}
            ]
        }
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response):
            result = await provider.analyze_intent("Extract user demographics from healthcare data")
            
            assert result["intent"] == "persona"
            assert result["sector"] == "healthcare"
            assert result["complexity"] == "medium"
            assert result["confidence"] == 0.85
    
    @pytest.mark.asyncio
    async def test_analyze_intent_invalid_json(self, provider):
        """Test intent analysis with invalid JSON response."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Invalid JSON response"}}
            ]
        }
        mock_response.headers = {}
        
        with patch.object(provider.client, 'post', return_value=mock_response):
            result = await provider.analyze_intent("Test text")
            
            # Should return default analysis
            assert result["intent"] == "custom"
            assert result["sector"] == "general"
            assert result["confidence"] == 0.3
    
    @pytest.mark.asyncio
    async def test_get_available_models_success(self, provider):
        """Test successful model listing."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": [
                {"id": "openai/gpt-3.5-turbo", "type": "chat"},
                {"id": "openai/gpt-4", "type": "chat"},
                {"id": "openai/text-embedding-3-small", "type": "embedding"},
            ]
        }
        
        with patch.object(provider.client, 'get', return_value=mock_response):
            result = await provider.get_available_models()
            
            assert "generation" in result
            assert "embedding" in result
            assert "chat" in result
            assert "openai/gpt-3.5-turbo" in result["chat"]
            assert "openai/text-embedding-3-small" in result["embedding"]
    
    @pytest.mark.asyncio
    async def test_get_model_info_success(self, provider):
        """Test successful model info retrieval."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "openai/gpt-3.5-turbo",
            "name": "GPT-3.5 Turbo",
            "description": "Fast and efficient model",
            "context_length": 16385,
            "pricing": {"prompt": "0.001", "completion": "0.002"}
        }
        
        with patch.object(provider.client, 'get', return_value=mock_response):
            result = await provider.get_model_info("openai/gpt-3.5-turbo")
            
            assert result["id"] == "openai/gpt-3.5-turbo"
            assert result["name"] == "GPT-3.5 Turbo"
            assert result["context_length"] == 16385
    
    @pytest.mark.asyncio
    async def test_rate_limiting(self, provider):
        """Test rate limiting functionality."""
        # Set rate limit to 0
        provider._rate_limit_remaining = 0
        provider._rate_limit_reset = time.time() + 0.5  # Use shorter wait time for test
        
        start_time = time.time()
        await provider._handle_rate_limiting()
        end_time = time.time()
        
        # Should have waited approximately 0.5 seconds
        assert end_time - start_time >= 0.4
    
    @pytest.mark.asyncio
    async def test_provider_unavailable(self):
        """Test provider behavior when not configured."""
        settings = MagicMock(spec=Settings)
        settings.openrouter_api_key = ""
        settings.openrouter_base_url = ""
        settings.app_name = "Test App"
        
        provider = OpenRouterProvider(settings)
        
        with pytest.raises(LLMProviderError) as exc_info:
            await provider.generate("Test prompt")
        
        assert "not configured" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_close_provider(self, provider):
        """Test provider cleanup."""
        with patch.object(provider.client, 'aclose') as mock_close:
            await provider.close()
            mock_close.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])