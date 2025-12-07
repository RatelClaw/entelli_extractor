"""Google Gemini LLM provider implementation."""

import json
import logging
from typing import Dict, List, Any, Optional

import google.generativeai as genai

from .provider import LLMProvider

logger = logging.getLogger(__name__)


class GeminiProvider(LLMProvider):
    """Google Gemini LLM provider implementation."""

    def __init__(self, api_key: str):
        """Initialize Gemini provider.
        
        Args:
            api_key: Google Gemini API key
        """
        if not api_key:
            raise ValueError("Gemini API key is required")
        
        genai.configure(api_key=api_key)
        self.generation_model = genai.GenerativeModel('gemini-2.0-flash-exp')
        # Initialize embedding model (if needed)
        self.embedding_model_name = 'models/embedding-001'
        
        logger.info("Initialized Gemini provider with gemini-2.0-flash-exp model")

    async def generate(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs: Any
    ) -> str:
        """Generate text completion from prompt using Gemini.
        
        Args:
            prompt: The input prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            **kwargs: Additional Gemini-specific parameters
            
        Returns:
            Generated text response
        """
        import asyncio
        from google.api_core.exceptions import ResourceExhausted
        
        max_retries = 3
        base_delay = 2.0  # Start with 2 seconds
        
        for attempt in range(max_retries):
            try:
                generation_config = genai.GenerationConfig(
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                    **kwargs
                )
                
                response = await self.generation_model.generate_content_async(
                    prompt,
                    generation_config=generation_config
                )
                
                return response.text
                
            except ResourceExhausted as e:
                # Extract retry delay from error message if available
                error_msg = str(e)
                retry_delay = base_delay * (2 ** attempt)  # Exponential backoff
                
                # Try to parse the suggested retry delay from the error
                if "retry in" in error_msg.lower():
                    try:
                        import re
                        match = re.search(r'retry in ([\d.]+)s', error_msg)
                        if match:
                            retry_delay = float(match.group(1))
                    except:
                        pass
                
                if attempt < max_retries - 1:
                    logger.warning(
                        f"Gemini API quota exceeded. Retrying in {retry_delay:.1f}s "
                        f"(attempt {attempt + 1}/{max_retries})"
                    )
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error(f"Gemini API quota exceeded after {max_retries} attempts")
                    raise
                    
            except Exception as e:
                logger.error(f"Error generating content with Gemini: {e}")
                raise

    async def embed(self, text: str) -> List[float]:
        """Generate embedding vector for text using Gemini.
        
        Args:
            text: Input text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        try:
            result = await genai.embed_content_async(
                model=self.embedding_model_name,
                content=text,
                task_type="retrieval_document"
            )
            
            return result['embedding']
        except Exception as e:
            logger.error(f"Error generating embedding with Gemini: {e}")
            raise

    async def analyze_intent(
        self,
        user_intent: str,
        output_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze user intent and output schema using Gemini.
        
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
            logger.error(f"Error analyzing intent with Gemini: {e}")
            raise

    def get_provider_name(self) -> str:
        """Get the name of the provider.
        
        Returns:
            Provider name 'gemini'
        """
        return "gemini"
