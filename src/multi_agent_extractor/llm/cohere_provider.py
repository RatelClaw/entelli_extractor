"""Cohere LLM provider implementation."""

import logging
import os
from typing import Dict, List, Any, Optional
import json

import cohere
from .provider import LLMProvider

logger = logging.getLogger(__name__)


class CohereProvider(LLMProvider):
    """Cohere LLM provider implementation."""

    def __init__(self, api_key: str, model: str = "command-r-plus"):
        """Initialize Cohere provider.
        
        Args:
            api_key: Cohere API key
            model: Model to use (default: command-r-plus)
        """
        if not api_key:
            raise ValueError("Cohere API key is required")
        
        # Initialize Cohere client (V2)
        try:
            self.client = cohere.ClientV2(api_key)
            logger.info(f"Initialized Cohere provider with {model} model")
        except Exception as e:
            logger.error(f"Failed to initialize Cohere client: {e}")
            raise
            
        self.model = model
        self.embedding_model = "embed-english-v3.0"  # Default embedding model

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        """Generate text completion from prompt using Cohere.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Cohere-specific parameters
            
        Returns:
            Generated text response
        """
        try:
            response = self.client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            # Helper to extract content depending on response structure
            content = response.message.content
            if isinstance(content, list):
                return "".join([m.text for m in content if hasattr(m, 'text')])
            return str(content)
            
        except Exception as e:
            logger.error(f"Error generating content with Cohere: {e}")
            raise

    async def embed(self, text: str) -> List[float]:
        """Generate embedding vector for text using Cohere.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            # According to Cohere V2 SDK, we use embed endpoint
            response = self.client.embed(
                texts=[text],
                model=self.embedding_model,
                input_type="search_document",
                embedding_types=["float"]
            )
            
            # Extract embeddings. Structure might vary slightly based on SDK version
            # V2 usually returns an object with embeddings property
            embeddings = response.embeddings
            
            # If embeddings is a dict (by type), access float
            if hasattr(embeddings, 'float_'):
                return embeddings.float_[0]
            elif isinstance(embeddings, dict) and 'float' in embeddings:
                return embeddings['float'][0]
            elif hasattr(response, 'embeddings') and isinstance(response.embeddings, list):
                 # Fallback for older V2 expected response or simple list
                 return response.embeddings[0]
            
            # Fallback exploration of response structure if needed
            # For now assume standard V2 response
            return getattr(embeddings, 'float_')[0]
            
        except Exception as e:
            logger.error(f"Error generating embedding with Cohere: {e}")
            raise

    async def analyze_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user intent and output schema using Cohere.
        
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
            response = await self.generate(prompt, temperature=0.3)
            
            # Clean up response to ensure valid JSON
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
            return {
                "objectives": [user_intent],
                "required_data_types": list(output_schema.keys()),
                "relationships": [],
                "extraction_hints": ["Analyze all provided data sources"],
                "complexity": "moderate"
            }
        except Exception as e:
            logger.error(f"Error analyzing intent with Cohere: {e}")
            raise

    def get_provider_name(self) -> str:
        """Get the name of the provider.
        
        Returns:
            Provider name 'cohere'
        """
        return "cohere"
