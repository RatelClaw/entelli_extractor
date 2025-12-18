"""
Abstract LLM Provider interface and base implementations.

Defines the contract that all LLM providers must implement,
following the Interface Segregation Principle.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from enum import Enum


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    
    Implements the Strategy pattern to allow different LLM providers
    to be used interchangeably throughout the system.
    """
    
    @abstractmethod
    async def generate(
        self, 
        prompt: str, 
        model: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        **kwargs
    ) -> str:
        """
        Generate text response from prompt.
        
        Args:
            prompt: Input prompt for generation
            model: Specific model to use (optional, uses default if None)
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0 to 1.0)
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Generated text response
            
        Raises:
            LLMProviderError: If generation fails
        """
        pass
    
    @abstractmethod
    async def embed(
        self, 
        text: str, 
        model: Optional[str] = None,
        **kwargs
    ) -> List[float]:
        """
        Generate embeddings for text.
        
        Args:
            text: Input text to embed
            model: Specific embedding model to use
            **kwargs: Additional provider-specific parameters
            
        Returns:
            List of embedding values
            
        Raises:
            LLMProviderError: If embedding generation fails
        """
        pass
    
    async def embed_batch(
        self, 
        texts: List[str], 
        model: Optional[str] = None,
        **kwargs
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts (batch processing).
        
        Default implementation calls embed() for each text individually.
        Providers can override this for more efficient batch processing.
        
        Args:
            texts: List of input texts to embed
            model: Specific embedding model to use
            **kwargs: Additional provider-specific parameters
            
        Returns:
            List of embedding vectors
            
        Raises:
            LLMProviderError: If embedding generation fails
        """
        embeddings = []
        for text in texts:
            embedding = await self.embed(text, model, **kwargs)
            embeddings.append(embedding)
        return embeddings
    
    @abstractmethod
    async def analyze_intent(
        self, 
        text: str, 
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Analyze user intent from text.
        
        Args:
            text: Input text to analyze
            context: Additional context for analysis
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Dictionary containing intent analysis results
            
        Raises:
            LLMProviderError: If intent analysis fails
        """
        pass
    
    @abstractmethod
    def get_available_models(self) -> Dict[str, List[str]]:
        """
        Get available models for this provider.
        
        Returns:
            Dictionary with model categories and available models
        """
        pass
    
    @abstractmethod
    def get_model_info(self, model: str) -> Dict[str, Any]:
        """
        Get information about a specific model.
        
        Args:
            model: Model identifier
            
        Returns:
            Dictionary containing model information
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Get the provider name."""
        pass
    
    @property
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available and configured."""
        pass


class LLMProviderError(Exception):
    """Base exception for LLM provider errors."""
    
    def __init__(self, message: str, provider: str, error_code: Optional[str] = None):
        self.message = message
        self.provider = provider
        self.error_code = error_code
        super().__init__(f"[{provider}] {message}")


class AuthenticationError(LLMProviderError):
    """Raised when authentication fails."""
    pass


class RateLimitError(LLMProviderError):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, message: str, provider: str, retry_after: Optional[int] = None):
        super().__init__(message, provider, "RATE_LIMIT")
        self.retry_after = retry_after


class ModelNotFoundError(LLMProviderError):
    """Raised when requested model is not available."""
    pass


class QuotaExceededError(LLMProviderError):
    """Raised when API quota is exceeded."""
    pass