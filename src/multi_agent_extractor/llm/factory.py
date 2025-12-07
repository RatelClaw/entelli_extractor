"""LLM provider factory for creating provider instances."""

import logging
from typing import Optional

from .provider import LLMProvider
from .gemini_provider import GeminiProvider
from .groq_provider import GroqProvider
from .cohere_provider import CohereProvider
from .huggingface_provider import HuggingFaceProvider
from ..config import SystemConfig

logger = logging.getLogger(__name__)


class LLMProviderFactory:
    """Factory for creating LLM provider instances."""

    @staticmethod
    def create_provider(
        provider_type: Optional[str] = None,
        config: Optional[SystemConfig] = None
    ) -> LLMProvider:
        """Create an LLM provider instance.
        
        Args:
            provider_type: Type of provider ('gemini', 'openai', 'anthropic').
                          If None, uses config.llm_provider
            config: System configuration. If None, uses default config
            
        Returns:
            LLM provider instance
            
        Raises:
            ValueError: If provider type is unsupported or API key is missing
        """
        if config is None:
            from ..config import get_config
            config = get_config()
        
        if provider_type is None:
            provider_type = config.llm_provider
        
        provider_type = provider_type.lower()
        
        if provider_type == "gemini":
            if not config.gemini_api_key:
                raise ValueError(
                    "GEMINI_API_KEY not found in environment. "
                    "Please set the GEMINI_API_KEY environment variable."
                )
            logger.info("Creating Gemini LLM provider")
            return GeminiProvider(api_key=config.gemini_api_key)
        
        elif provider_type == "openai":
            if not config.openai_api_key:
                raise ValueError(
                    "OPENAI_API_KEY not found in environment. "
                    "Please set the OPENAI_API_KEY environment variable."
                )
            # Placeholder for future OpenAI implementation
            raise NotImplementedError(
                "OpenAI provider is not yet implemented. "
                "Currently supported providers: gemini"
            )
        
        elif provider_type == "anthropic":
            if not config.anthropic_api_key:
                raise ValueError(
                    "ANTHROPIC_API_KEY not found in environment. "
                    "Please set the ANTHROPIC_API_KEY environment variable."
                )
            # Placeholder for future Anthropic implementation
            raise NotImplementedError(
                "Anthropic provider is not yet implemented. "
                "Currently supported providers: gemini, groq"
            )
        
        elif provider_type == "groq":
            if not config.groq_api_key:
                raise ValueError(
                    "GROQ_API_KEY not found in environment. "
                    "Please set the GROQ_API_KEY environment variable."
                )
            logger.info("Creating Groq LLM provider")
            return GroqProvider(api_key=config.groq_api_key)
            
        elif provider_type == "cohere":
            if not config.cohere_api_key:
                raise ValueError(
                    "COHERE_API_KEY not found in environment. "
                    "Please set the COHERE_API_KEY environment variable."
                )
            logger.info("Creating Cohere LLM provider")
            return CohereProvider(api_key=config.cohere_api_key)
            
        elif provider_type == "huggingface":
            if not config.hf_token:
                raise ValueError(
                    "HF_TOKEN not found in environment. "
                    "Please set the HF_TOKEN environment variable."
                )
            logger.info("Creating Hugging Face LLM provider")
            return HuggingFaceProvider(api_token=config.hf_token)
        
        else:
            raise ValueError(
                f"Unsupported LLM provider: {provider_type}. "
                f"Supported providers: gemini, groq, cohere, huggingface, openai (coming soon), anthropic (coming soon)"
            )
