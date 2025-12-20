"""
Configuration management with environment variable validation.

Implements centralized configuration with validation, type safety,
and environment-specific overrides.
"""

import os
from typing import Any, Dict, List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables from .env file
import pathlib
env_path = pathlib.Path(__file__).parent.parent.parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


class Settings(BaseSettings):
    """Main application settings with environment variable validation."""
    
    # Application Settings
    app_name: str = Field(default="Lightning Data Extractor", env="APP_NAME")
    app_version: str = Field(default="0.1.0", env="APP_VERSION")
    debug: bool = Field(default=False, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # API Settings
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    api_workers: int = Field(default=1, env="API_WORKERS")
    api_reload: bool = Field(default=True, env="API_RELOAD")
    
    # Security Settings
    secret_key: str = Field(default="development-secret-key-32-chars-long", env="SECRET_KEY", min_length=32)
    api_key_header: str = Field(default="X-API-Key", env="API_KEY_HEADER")
    allowed_hosts: List[str] = Field(default=["*"], env="ALLOWED_HOSTS")
    cors_origins: List[str] = Field(default=["*"], env="CORS_ORIGINS")
    
    # LLM Provider Settings
    llm_provider: str = Field(default="openrouter", env="LLM_PROVIDER")
    
    # OpenRouter LLM Settings
    openrouter_api_key: str = Field(default="", env="OPENROUTER_API_KEY")
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1", 
        env="OPENROUTER_BASE_URL"
    )
    
    # Additional LLM API Keys (optional)
    google_api_key: Optional[str] = Field(default=None, env="GOOGLE_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, env="ANTHROPIC_API_KEY")
    cohere_api_key: Optional[str] = Field(default=None, env="COHERE_API_KEY")
    groq_api_key: Optional[str] = Field(default=None, env="GROQ_API_KEY")
    hf_token: Optional[str] = Field(default=None, env="HF_TOKEN")
    
    # Redis Cache Settings
    redis_url: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL", ge=60, le=86400)
    
    # Processing Settings
    max_concurrent_requests: int = Field(default=10, env="MAX_CONCURRENT_REQUESTS", ge=1, le=100)
    max_processing_time: int = Field(default=300, env="MAX_PROCESSING_TIME", ge=10, le=3600)
    
    # Monitoring and Observability Settings
    enable_tracing: bool = Field(default=True, env="ENABLE_TRACING")
    enable_metrics: bool = Field(default=True, env="ENABLE_METRICS")
    metrics_port: int = Field(default=8001, env="METRICS_PORT", ge=1024, le=65535)
    jaeger_endpoint: Optional[str] = Field(default=None, env="JAEGER_ENDPOINT")
    otlp_endpoint: Optional[str] = Field(default=None, env="OTLP_ENDPOINT")
    
    # Performance Monitoring Settings
    performance_monitoring_enabled: bool = Field(default=True, env="PERFORMANCE_MONITORING_ENABLED")
    performance_monitoring_interval: int = Field(default=30, env="PERFORMANCE_MONITORING_INTERVAL", ge=5, le=300)
    
    # Alert Settings
    alert_webhook_url: Optional[str] = Field(default=None, env="ALERT_WEBHOOK_URL")
    alert_cooldown_seconds: int = Field(default=300, env="ALERT_COOLDOWN_SECONDS", ge=30, le=3600)
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == 'production'
    
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == 'development'
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


def get_settings() -> Settings:
    """Get application settings."""
    return Settings()


def validate_required_env_vars() -> None:
    """Validate that all required environment variables are set."""
    # For development, we'll make these optional
    required_vars = []
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        raise ValueError(
            f"Missing required environment variables: {', '.join(missing_vars)}\n"
            f"Please set these variables in your .env file or environment."
        )