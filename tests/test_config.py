"""Tests for configuration management."""

import os
import pytest
from src.multi_agent_extractor.config import SystemConfig


def test_system_config_defaults():
    """Test that SystemConfig has correct default values."""
    config = SystemConfig()
    
    assert config.llm_provider == "gemini"
    assert config.embedding_model == "auto"
    assert config.vector_db_path == "./data/chromadb"
    assert config.redis_url == "redis://localhost:6379"
    assert config.max_concurrent_agents == 10
    assert config.request_timeout == 300
    assert config.enable_caching is True
    assert config.log_level == "INFO"


def test_system_config_from_env(monkeypatch):
    """Test that SystemConfig loads from environment variables."""
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("REDIS_URL", "redis://custom:6380")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    
    config = SystemConfig()
    
    assert config.llm_provider == "openai"
    assert config.redis_url == "redis://custom:6380"
    assert config.log_level == "DEBUG"


def test_validate_provider_config_gemini_missing_key():
    """Test validation fails when Gemini API key is missing."""
    config = SystemConfig(llm_provider="gemini", gemini_api_key=None)
    
    with pytest.raises(ValueError, match="GEMINI_API_KEY is required"):
        config.validate_provider_config()


def test_validate_provider_config_gemini_with_key():
    """Test validation passes when Gemini API key is present."""
    config = SystemConfig(llm_provider="gemini", gemini_api_key="test_key")
    
    # Should not raise
    config.validate_provider_config()
