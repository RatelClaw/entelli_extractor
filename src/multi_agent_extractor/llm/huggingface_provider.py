"""Hugging Face Inference API provider implementation."""

import logging
import requests
from typing import Dict, List, Any, Optional
import json

from .provider import LLMProvider

logger = logging.getLogger(__name__)


class HuggingFaceProvider(LLMProvider):
    """Hugging Face Inference API provider implementation."""

    def __init__(self, api_token: str, model: str = "BAAI/bge-small-en-v1.5"):
        """Initialize Hugging Face provider.
        
        Args:
            api_token: Hugging Face API token
            model: Model to use for embeddings (default: BAAI/bge-small-en-v1.5)
        """
        if not api_token:
            raise ValueError("Hugging Face API token is required")
            
        self.api_token = api_token
        self.model = model
        # Use the updated router URL as per recent API changes
        self.api_url = f"https://router.huggingface.co/hf-inference/models/{model}"
        self.headers = {"Authorization": f"Bearer {api_token}"}
        
        logger.info(f"Initialized Hugging Face provider with {model}")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        """Generate text completion from prompt.
        
        Note: This specific implementation is optimized for embeddings. 
        Generation using sentence-transformers model might not be ideal, 
        but included for interface compliance.
        """
        raise NotImplementedError("HuggingFaceProvider currently optimized for embeddings only")

    async def embed(self, text: str) -> List[float]:
        """Generate embedding vector for text using HF Inference API.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            # HF API expects a list of strings for feature extraction
            payload = {
                "inputs": [text],
                "options": {"wait_for_model": True}
            }
            
            # Use sync request
            response = requests.post(self.api_url, headers=self.headers, json=payload)
            
            # Log error details if 400/etc
            if not response.ok:
                logger.error(f"HF API Error: {response.text}")
                
            response.raise_for_status()
            
            # Parse response
            # HF feature-extraction returns a list of floats (the embedding) directly
            # or a list of list of floats if multiple inputs
            result = response.json()
            
            if isinstance(result, list):
                if isinstance(result[0], list):
                    # Batch result (though we sent one)
                    return result[0]
                elif isinstance(result[0], float):
                    # Single embedding
                    return result
            
            raise ValueError(f"Unexpected response format from HF: {type(result)}")
            
        except Exception as e:
            logger.error(f"Error generating embedding with Hugging Face: {e}")
            raise

    async def analyze_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user intent. Not supported by embedding model."""
        raise NotImplementedError("Intent analysis not supported by embedding-only provider")

    def get_provider_name(self) -> str:
        """Get the name of the provider.
        
        Returns:
            Provider name 'huggingface'
        """
        return "huggingface"
