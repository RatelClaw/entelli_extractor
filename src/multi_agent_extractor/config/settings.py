"""System configuration management."""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SystemConfig(BaseSettings):
    """System configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM Provider Configuration
    llm_provider: str = Field(default="gemini", description="LLM provider to use")
    gemini_api_key: Optional[str] = Field(default=None, description="Google Gemini API key")
    google_api_key: Optional[str] = Field(default=None, description="Google API key (alias for gemini_api_key)")
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    anthropic_api_key: Optional[str] = Field(default=None, description="Anthropic API key")
    groq_api_key: Optional[str] = Field(default=None, description="Groq API key")
    cohere_api_key: Optional[str] = Field(default=None, description="Cohere API key")
    hf_token: Optional[str] = Field(default=None, description="Hugging Face API token")
    
    # Embedding Configuration
    embedding_model: str = Field(default="auto", description="Embedding model to use")
    
    # Vector Database Configuration
    vector_db_path: str = Field(
        default="./data/chromadb",
        description="Path to ChromaDB storage"
    )
    
    # Redis Configuration
    redis_url: str = Field(
        default="redis://localhost:6379",
        description="Redis connection URL"
    )
    redis_max_connections: int = Field(default=10, description="Redis connection pool size")
    
    # Agent Configuration
    max_concurrent_agents: int = Field(
        default=10,
        description="Maximum number of concurrent agents"
    )
    agent_timeout: int = Field(default=300, description="Agent execution timeout in seconds")
    
    # Request Configuration
    request_timeout: int = Field(default=300, description="Request timeout in seconds")
    max_retries: int = Field(default=3, description="Maximum retry attempts")
    retry_base_delay: float = Field(default=1.0, description="Base delay for exponential backoff")
    
    # Caching Configuration
    enable_caching: bool = Field(default=True, description="Enable caching")
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")
    
    # Logging and Observability
    log_level: str = Field(default="INFO", description="Logging level")
    enable_tracing: bool = Field(default=True, description="Enable OpenTelemetry tracing")
    enable_metrics: bool = Field(default=True, description="Enable Prometheus metrics")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", description="API host")
    api_port: int = Field(default=8000, description="API port")
    api_workers: int = Field(default=4, description="Number of API workers")
    enable_cors: bool = Field(default=True, description="Enable CORS")
    
    # Security Configuration
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    rate_limit_per_minute: int = Field(default=60, description="Rate limit per minute")
    
    # File Processing Configuration
    max_file_size_mb: int = Field(default=100, description="Maximum file size in MB")
    chunk_size_rows: int = Field(default=10000, description="Chunk size for large datasets")
    
    def validate_provider_config(self) -> None:
        """Validate that required API keys are present for the selected provider."""
        # Support both GEMINI_API_KEY and GOOGLE_API_KEY
        # Support both GEMINI_API_KEY and GOOGLE_API_KEY globally
        # This ensures fallback to Gemini works even if main provider is different
        if not self.gemini_api_key and self.google_api_key:
            self.gemini_api_key = self.google_api_key

        if self.llm_provider == "gemini":
            if not self.gemini_api_key:
                raise ValueError("GEMINI_API_KEY or GOOGLE_API_KEY is required when using Gemini provider")
        elif self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when using OpenAI provider")
        elif self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when using Anthropic provider")
        elif self.llm_provider == "groq" and not self.groq_api_key:
            raise ValueError("GROQ_API_KEY is required when using Groq provider")
        elif self.llm_provider == "cohere" and not self.cohere_api_key:
            raise ValueError("COHERE_API_KEY is required when using Cohere provider")
        elif self.llm_provider == "huggingface" and not self.hf_token:
            raise ValueError("HF_TOKEN is required when using Hugging Face provider")


# Global config instance
_config: Optional[SystemConfig] = None


def get_config() -> SystemConfig:
    """Get or create the global configuration instance."""
    global _config
    if _config is None:
        _config = SystemConfig()
        _config.validate_provider_config()
    return _config
