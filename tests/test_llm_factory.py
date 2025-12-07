"""Tests for LLM provider factory."""

import pytest
from src.multi_agent_extractor.llm import LLMProviderFactory, GeminiProvider
from src.multi_agent_extractor.config import SystemConfig


def test_create_gemini_provider():
    """Test creating Gemini provider with valid API key."""
    config = SystemConfig(llm_provider="gemini", gemini_api_key="test_key")
    
    provider = LLMProviderFactory.create_provider(config=config)
    
    assert isinstance(provider, GeminiProvider)
    assert provider.get_provider_name() == "gemini"


def test_create_provider_missing_api_key():
    """Test that factory raises error when API key is missing."""
    config = SystemConfig(llm_provider="gemini", gemini_api_key=None)
    
    with pytest.raises(ValueError, match="GEMINI_API_KEY not found"):
        LLMProviderFactory.create_provider(config=config)


def test_create_provider_unsupported_type():
    """Test that factory raises error for unsupported provider."""
    config = SystemConfig(llm_provider="unsupported", gemini_api_key="test_key")
    
    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        LLMProviderFactory.create_provider(config=config)


def test_create_provider_openai_not_implemented():
    """Test that OpenAI provider raises NotImplementedError."""
    config = SystemConfig(llm_provider="openai", openai_api_key="test_key")
    
    with pytest.raises(NotImplementedError, match="OpenAI provider is not yet implemented"):
        LLMProviderFactory.create_provider(config=config)
