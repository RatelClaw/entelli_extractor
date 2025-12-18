"""
OpenRouter LLM Provider implementation.

Provides integration with OpenRouter API for accessing multiple LLM models
with intelligent model selection, rate limiting, and error handling.
"""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional
import httpx
import logging
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log
)

from ..core.config import Settings
from .provider import (
    LLMProvider,
    LLMProviderError,
    AuthenticationError,
    RateLimitError,
    ModelNotFoundError,
    QuotaExceededError
)
from .model_selector import TaskType, TaskComplexity, SpeedRequirement

logger = logging.getLogger(__name__)


class OpenRouterProvider(LLMProvider):
    """
    OpenRouter LLM provider implementation.
    
    Provides access to multiple LLM models through OpenRouter's unified API
    with intelligent model selection, rate limiting, and comprehensive error handling.
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.openrouter_base_url
        self.api_key = settings.openrouter_api_key
        self.app_name = settings.app_name
        
        # HTTP client with connection pooling and timeouts
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=httpx.Timeout(60.0, connect=10.0),
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "HTTP-Referer": "https://lightning-extractor.ai",
                "X-Title": self.app_name,
                "Content-Type": "application/json"
            }
        )
        
        # Rate limiting state
        self._rate_limit_remaining = 1000
        self._rate_limit_reset = time.time()
        self._last_request_time = 0.0
        
        # Model cache
        self._available_models: Optional[Dict[str, List[str]]] = None
        self._model_info_cache: Dict[str, Dict[str, Any]] = {}
        
        # Default models for different tasks
        self.default_models = {
            TaskType.TEXT_GENERATION: "openai/gpt-3.5-turbo",
            TaskType.EMBEDDING: "openai/text-embedding-3-small",
            TaskType.INTENT_ANALYSIS: "anthropic/claude-3-haiku",
            TaskType.SCHEMA_ANALYSIS: "openai/gpt-4-turbo",
            TaskType.ENTITY_EXTRACTION: "openai/gpt-3.5-turbo",
            TaskType.DOCUMENT_SUMMARIZATION: "anthropic/claude-3-sonnet",
            TaskType.QUERY_GENERATION: "openai/gpt-4-turbo",
        }
    
    @property
    def provider_name(self) -> str:
        """Get the provider name."""
        return "openrouter"
    
    @property
    def is_available(self) -> bool:
        """Check if the provider is available and configured."""
        return bool(self.api_key and self.base_url)
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((RateLimitError, httpx.RequestError)),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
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
            **kwargs: Additional OpenRouter-specific parameters
            
        Returns:
            Generated text response
            
        Raises:
            LLMProviderError: If generation fails
        """
        if not self.is_available:
            raise LLMProviderError("OpenRouter provider not configured", self.provider_name)
        
        # Use default model if none specified
        if model is None:
            model = self.default_models[TaskType.TEXT_GENERATION]
        
        # Prepare request payload
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens or 4096,
            "temperature": temperature or 0.7,
            **kwargs
        }
        
        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}
        
        try:
            # Rate limiting
            await self._handle_rate_limiting()
            
            # Make request
            response = await self.client.post("/chat/completions", json=payload)
            
            # Update rate limit info
            self._update_rate_limit_info(response.headers)
            
            # Handle response
            if response.status_code == 200:
                data = response.json()
                if "choices" in data and data["choices"]:
                    content = data["choices"][0]["message"]["content"]
                    logger.debug(f"Generated {len(content)} characters with model {model}")
                    return content
                else:
                    raise LLMProviderError(
                        "No content in response", 
                        self.provider_name
                    )
            
            elif response.status_code == 401:
                raise AuthenticationError(
                    "Invalid API key", 
                    self.provider_name
                )
            
            elif response.status_code == 429:
                retry_after = int(response.headers.get("retry-after", 60))
                raise RateLimitError(
                    "Rate limit exceeded", 
                    self.provider_name,
                    retry_after=retry_after
                )
            
            elif response.status_code == 404:
                raise ModelNotFoundError(
                    f"Model '{model}' not found", 
                    self.provider_name
                )
            
            elif response.status_code == 402:
                raise QuotaExceededError(
                    "API quota exceeded", 
                    self.provider_name
                )
            
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                raise LLMProviderError(error_msg, self.provider_name)
                
        except httpx.RequestError as e:
            raise LLMProviderError(f"Request failed: {str(e)}", self.provider_name)
        except json.JSONDecodeError as e:
            raise LLMProviderError(f"Invalid JSON response: {str(e)}", self.provider_name)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((RateLimitError, httpx.RequestError)),
        before_sleep=before_sleep_log(logger, logging.WARNING)
    )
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
            **kwargs: Additional OpenRouter-specific parameters
            
        Returns:
            List of embedding values
            
        Raises:
            LLMProviderError: If embedding generation fails
        """
        if not self.is_available:
            raise LLMProviderError("OpenRouter provider not configured", self.provider_name)
        
        # Use default embedding model if none specified
        if model is None:
            model = self.default_models[TaskType.EMBEDDING]
        
        # Prepare request payload
        payload = {
            "model": model,
            "input": text,
            **kwargs
        }
        
        # Remove None values
        payload = {k: v for k, v in payload.items() if v is not None}
        
        try:
            # Rate limiting
            await self._handle_rate_limiting()
            
            # Make request
            response = await self.client.post("/embeddings", json=payload)
            
            # Update rate limit info
            self._update_rate_limit_info(response.headers)
            
            # Handle response
            if response.status_code == 200:
                data = response.json()
                if "data" in data and data["data"]:
                    embedding = data["data"][0]["embedding"]
                    logger.debug(f"Generated embedding of dimension {len(embedding)} with model {model}")
                    return embedding
                else:
                    raise LLMProviderError(
                        "No embedding data in response", 
                        self.provider_name
                    )
            
            elif response.status_code == 401:
                raise AuthenticationError(
                    "Invalid API key", 
                    self.provider_name
                )
            
            elif response.status_code == 429:
                retry_after = int(response.headers.get("retry-after", 60))
                raise RateLimitError(
                    "Rate limit exceeded", 
                    self.provider_name,
                    retry_after=retry_after
                )
            
            elif response.status_code == 404:
                raise ModelNotFoundError(
                    f"Embedding model '{model}' not found", 
                    self.provider_name
                )
            
            elif response.status_code == 402:
                raise QuotaExceededError(
                    "API quota exceeded", 
                    self.provider_name
                )
            
            else:
                error_msg = f"HTTP {response.status_code}: {response.text}"
                raise LLMProviderError(error_msg, self.provider_name)
                
        except httpx.RequestError as e:
            raise LLMProviderError(f"Request failed: {str(e)}", self.provider_name)
        except json.JSONDecodeError as e:
            raise LLMProviderError(f"Invalid JSON response: {str(e)}", self.provider_name)
    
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
            **kwargs: Additional parameters
            
        Returns:
            Dictionary containing intent analysis results
            
        Raises:
            LLMProviderError: If intent analysis fails
        """
        # Build analysis prompt
        prompt = self._build_intent_analysis_prompt(text, context)
        
        # Use fast model for intent analysis
        model = self.default_models[TaskType.INTENT_ANALYSIS]
        
        try:
            # Generate analysis
            response = await self.generate(
                prompt=prompt,
                model=model,
                max_tokens=1024,
                temperature=0.1,  # Low temperature for consistent analysis
                **kwargs
            )
            
            # Parse structured response
            return self._parse_intent_response(response)
            
        except Exception as e:
            logger.error(f"Intent analysis failed: {e}")
            raise LLMProviderError(f"Intent analysis failed: {str(e)}", self.provider_name)
    
    def _build_intent_analysis_prompt(
        self, 
        text: str, 
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build prompt for intent analysis."""
        
        context_str = ""
        if context:
            context_str = f"\nContext: {json.dumps(context, indent=2)}"
        
        return f"""Analyze the following text to determine the user's extraction intent and requirements.

Text to analyze: "{text}"{context_str}

Please provide a structured analysis in JSON format with the following fields:
- "intent": The primary extraction intent (persona, knowledge_graph, financial_analysis, document_rag, custom)
- "sector": The target domain sector (healthcare, finance, education, retail, technology, general)
- "complexity": Task complexity level (low, medium, high, critical)
- "speed_requirement": Speed requirement (real_time, fast, standard, batch)
- "key_entities": List of key entities or concepts mentioned
- "extraction_goals": List of specific extraction goals
- "confidence": Confidence score (0.0 to 1.0)

Respond with valid JSON only:"""
    
    def _parse_intent_response(self, response: str) -> Dict[str, Any]:
        """Parse intent analysis response."""
        try:
            # Try to extract JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            
            data = json.loads(response)
            
            # Validate required fields
            required_fields = ["intent", "sector", "complexity", "confidence"]
            for field in required_fields:
                if field not in data:
                    data[field] = "unknown" if field != "confidence" else 0.5
            
            # Ensure confidence is a float
            data["confidence"] = float(data.get("confidence", 0.5))
            
            return data
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"Failed to parse intent response as JSON: {e}")
            # Return default analysis
            return {
                "intent": "custom",
                "sector": "general",
                "complexity": "medium",
                "speed_requirement": "standard",
                "key_entities": [],
                "extraction_goals": [],
                "confidence": 0.3
            }
    
    async def get_available_models(self) -> Dict[str, List[str]]:
        """
        Get available models for this provider.
        
        Returns:
            Dictionary with model categories and available models
        """
        if self._available_models is not None:
            return self._available_models
        
        try:
            response = await self.client.get("/models")
            
            if response.status_code == 200:
                data = response.json()
                models = data.get("data", [])
                
                # Categorize models
                categorized = {
                    "generation": [],
                    "embedding": [],
                    "chat": [],
                    "completion": []
                }
                
                for model in models:
                    model_id = model.get("id", "")
                    model_type = model.get("type", "")
                    
                    if "embedding" in model_id.lower() or model_type == "embedding":
                        categorized["embedding"].append(model_id)
                    elif "gpt" in model_id.lower() or "claude" in model_id.lower():
                        categorized["chat"].append(model_id)
                        categorized["generation"].append(model_id)
                    else:
                        categorized["completion"].append(model_id)
                        categorized["generation"].append(model_id)
                
                self._available_models = categorized
                return categorized
            
            else:
                logger.warning(f"Failed to fetch models: HTTP {response.status_code}")
                # Return default models
                return {
                    "generation": list(self.default_models.values()),
                    "embedding": [self.default_models[TaskType.EMBEDDING]],
                    "chat": [self.default_models[TaskType.TEXT_GENERATION]],
                }
                
        except Exception as e:
            logger.error(f"Failed to fetch available models: {e}")
            # Return default models
            return {
                "generation": list(self.default_models.values()),
                "embedding": [self.default_models[TaskType.EMBEDDING]],
                "chat": [self.default_models[TaskType.TEXT_GENERATION]],
            }
    
    async def get_model_info(self, model: str) -> Dict[str, Any]:
        """
        Get information about a specific model.
        
        Args:
            model: Model identifier
            
        Returns:
            Dictionary containing model information
        """
        if model in self._model_info_cache:
            return self._model_info_cache[model]
        
        try:
            response = await self.client.get(f"/models/{model}")
            
            if response.status_code == 200:
                data = response.json()
                self._model_info_cache[model] = data
                return data
            else:
                # Return basic info if API call fails
                basic_info = {
                    "id": model,
                    "name": model,
                    "description": f"Model {model}",
                    "context_length": 4096,
                    "pricing": {"prompt": "0.001", "completion": "0.002"}
                }
                self._model_info_cache[model] = basic_info
                return basic_info
                
        except Exception as e:
            logger.error(f"Failed to fetch model info for {model}: {e}")
            # Return basic info
            basic_info = {
                "id": model,
                "name": model,
                "description": f"Model {model}",
                "context_length": 4096,
                "pricing": {"prompt": "0.001", "completion": "0.002"}
            }
            self._model_info_cache[model] = basic_info
            return basic_info
    
    async def _handle_rate_limiting(self):
        """Handle rate limiting with intelligent backoff."""
        current_time = time.time()
        
        # Check if we need to wait for rate limit reset
        if self._rate_limit_remaining <= 1 and current_time < self._rate_limit_reset:
            wait_time = self._rate_limit_reset - current_time
            logger.info(f"Rate limit reached, waiting {wait_time:.2f} seconds")
            await asyncio.sleep(wait_time)
        
        # Ensure minimum time between requests (100ms)
        time_since_last = current_time - self._last_request_time
        if time_since_last < 0.1:
            await asyncio.sleep(0.1 - time_since_last)
        
        self._last_request_time = time.time()
    
    def _update_rate_limit_info(self, headers: Dict[str, str]):
        """Update rate limit information from response headers."""
        try:
            if "x-ratelimit-remaining" in headers:
                self._rate_limit_remaining = int(headers["x-ratelimit-remaining"])
            
            if "x-ratelimit-reset" in headers:
                self._rate_limit_reset = float(headers["x-ratelimit-reset"])
            
        except (ValueError, KeyError):
            # Ignore header parsing errors
            pass