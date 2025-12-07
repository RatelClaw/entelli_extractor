"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        """Generate text completion from prompt.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Generated text response
        """
        pass

    @abstractmethod
    async def embed(self, text: str) -> List[float]:
        """Generate embedding vector for text.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        pass

    @abstractmethod
    async def analyze_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user intent and output schema to extract structured information.
        
        Args:
            user_intent: Natural language description of user's goal
            output_schema: Desired output schema structure
            
        Returns:
            Structured analysis containing objectives, data types, and extraction hints
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Get the name of the provider.
        
        Returns:
            Provider name (e.g., 'gemini', 'openai', 'anthropic')
        """
        pass
