"""Groq LLM provider implementation using OpenAI-compatible API."""

import json
import logging
from typing import Dict, List, Any, Optional

from openai import AsyncOpenAI

from .provider import LLMProvider

logger = logging.getLogger(__name__)


class GroqProvider(LLMProvider):
    """Groq LLM provider implementation using OpenAI-compatible API."""

    def __init__(self, api_key: str, model: str = "llama-3.3-70b-versatile"):
        """Initialize Groq provider.
        
        Args:
            api_key: Groq API key
            model: Model to use (default: llama-3.3-70b-versatile)
        """
        if not api_key:
            raise ValueError("Groq API key is required")
        
        self.client = AsyncOpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
        )
        self.model = model
        
        logger.info(f"Initialized Groq provider with {model} model")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        """Generate text completion from prompt using Groq.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Groq-specific parameters
            
        Returns:
            Generated text response
        """
        try:
            # Set default max_tokens if not provided
            if max_tokens is None:
                max_tokens = 2000
            
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"Error generating content with Groq: {e}")
            raise

    async def embed(self, text: str) -> List[float]:
        """Generate embedding vector for text.
        
        Note: Groq does not provide embedding models. This method raises NotImplementedError.
        Consider using a separate embedding service or falling back to Gemini for embeddings.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
            
        Raises:
            NotImplementedError: Groq does not support embeddings
        """
        raise NotImplementedError(
            "Groq does not provide embedding models. "
            "Please use a different provider for embeddings (e.g., Gemini, OpenAI, or Cohere)."
        )

    async def analyze_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user intent and output schema using Groq.
        
        Args:
            user_intent: Natural language description of user's goal
            output_schema: Desired output schema structure
            
        Returns:
            Structured analysis containing objectives, data types, and extraction hints
        """
        prompt = f"""Analyze the following user intent and output schema.
Extract the key objectives, required data types, and relationships.

User Intent: {user_intent}

Output Schema:
{json.dumps(output_schema, indent=2)}

Return a JSON object with the following structure:
{{
    "objectives": ["list of key goals the user wants to achieve"],
    "required_data_types": ["list of data types needed (e.g., string, number, date, list)"],
    "relationships": ["list of relationships between fields"],
    "extraction_hints": ["suggestions for where to find this data"],
    "complexity": "simple|moderate|complex"
}}

Respond ONLY with valid JSON, no additional text."""

        try:
            response = await self.generate(prompt, temperature=0.3, max_tokens=1000)
            
            # Try to parse JSON from response
            # Sometimes the model includes markdown code blocks
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            analysis = json.loads(response_text.strip())
            return analysis
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse intent analysis JSON: {e}")
            logger.error(f"Response was: {response}")
            # Return a basic fallback structure
            return {
                "objectives": [user_intent],
                "required_data_types": list(output_schema.keys()),
                "relationships": [],
                "extraction_hints": ["Analyze all provided data sources"],
                "complexity": "moderate"
            }
        except Exception as e:
            logger.error(f"Error analyzing intent with Groq: {e}")
            raise

    def get_provider_name(self) -> str:
        """Get the name of the provider.
        
        Returns:
            Provider name 'groq'
        """
        return "groq"
