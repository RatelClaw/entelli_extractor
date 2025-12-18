"""
Tests for configuration management.
"""

import pytest
import os
from lightning_extractor.core.config import Settings


def test_settings_with_env_vars(monkeypatch):
    """Test settings with environment variables."""
    # Set required environment variables
    monkeypatch.setenv("SECRET_KEY", "a" * 32)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    
    settings = Settings()
    
    assert settings.secret_key == "a" * 32
    assert settings.openrouter_api_key == "test-key"
    assert settings.app_name == "Lightning Data Extractor"


def test_settings_validation_missing_required():
    """Test settings validation with missing required fields."""
    # Test by trying to create Settings with explicit empty values
    with pytest.raises(Exception):
        Settings(
            secret_key="",  # Too short
            openrouter_api_key=""
        )


def test_environment_methods(monkeypatch):
    """Test environment helper methods."""
    monkeypatch.setenv("SECRET_KEY", "a" * 32)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("ENVIRONMENT", "production")
    
    settings = Settings()
    
    assert settings.is_production()
    assert not settings.is_development()
    
    monkeypatch.setenv("ENVIRONMENT", "development")
    settings = Settings()
    
    assert not settings.is_production()
    assert settings.is_development()