"""
Intelligent model selection based on task requirements.

Implements smart model selection considering task complexity, speed requirements,
cost optimization, and provider capabilities.
"""

from enum import Enum
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


class TaskType(str, Enum):
    """Types of tasks for model selection."""
    TEXT_GENERATION = "text_generation"
    EMBEDDING = "embedding"
    INTENT_ANALYSIS = "intent_analysis"
    SCHEMA_ANALYSIS = "schema_analysis"
    ENTITY_EXTRACTION = "entity_extraction"
    DOCUMENT_SUMMARIZATION = "document_summarization"
    QUERY_GENERATION = "query_generation"


class TaskComplexity(str, Enum):
    """Task complexity levels."""
    LOW = "low"          # Simple tasks, fast models preferred
    MEDIUM = "medium"    # Balanced tasks, good quality/speed tradeoff
    HIGH = "high"        # Complex tasks, quality over speed
    CRITICAL = "critical" # Mission-critical tasks, best available model


class SpeedRequirement(str, Enum):
    """Speed requirement levels."""
    REAL_TIME = "real_time"      # <1 second response
    FAST = "fast"                # <5 seconds response
    STANDARD = "standard"        # <15 seconds response
    BATCH = "batch"              # No time constraint


@dataclass
class ModelCapabilities:
    """Model capabilities and characteristics."""
    max_tokens: int
    cost_per_1k_tokens: float
    avg_response_time: float  # seconds
    quality_score: float      # 0.0 to 1.0
    supports_streaming: bool
    context_window: int
    specializations: List[str]  # e.g., ["code", "math", "reasoning"]


@dataclass
class TaskRequirements:
    """Requirements for a specific task."""
    task_type: TaskType
    complexity: TaskComplexity
    speed_requirement: SpeedRequirement
    max_cost_per_request: Optional[float] = None
    required_context_length: Optional[int] = None
    preferred_specializations: Optional[List[str]] = None
    streaming_required: bool = False


class ModelSelector:
    """
    Intelligent model selector that chooses optimal models based on task requirements.
    
    Implements a scoring system that considers:
    - Task complexity and type
    - Speed requirements
    - Cost constraints
    - Model capabilities
    - Provider availability
    """
    
    def __init__(self):
        self.model_registry: Dict[str, ModelCapabilities] = {}
        self.provider_models: Dict[str, List[str]] = {}
        self._initialize_model_registry()
    
    def _initialize_model_registry(self):
        """Initialize the model registry with known model capabilities."""
        
        # OpenRouter models with estimated capabilities
        self.model_registry.update({
            # Fast, cost-effective models
            "openai/gpt-3.5-turbo": ModelCapabilities(
                max_tokens=4096,
                cost_per_1k_tokens=0.002,
                avg_response_time=1.5,
                quality_score=0.75,
                supports_streaming=True,
                context_window=16385,
                specializations=["general", "chat"]
            ),
            
            # High-quality models
            "openai/gpt-4": ModelCapabilities(
                max_tokens=8192,
                cost_per_1k_tokens=0.03,
                avg_response_time=8.0,
                quality_score=0.95,
                supports_streaming=True,
                context_window=8192,
                specializations=["reasoning", "analysis", "complex_tasks"]
            ),
            
            "openai/gpt-4-turbo": ModelCapabilities(
                max_tokens=4096,
                cost_per_1k_tokens=0.01,
                avg_response_time=4.0,
                quality_score=0.92,
                supports_streaming=True,
                context_window=128000,
                specializations=["reasoning", "analysis", "long_context"]
            ),
            
            # Specialized models
            "anthropic/claude-3-haiku": ModelCapabilities(
                max_tokens=4096,
                cost_per_1k_tokens=0.00025,
                avg_response_time=1.0,
                quality_score=0.80,
                supports_streaming=True,
                context_window=200000,
                specializations=["fast", "analysis"]
            ),
            
            "anthropic/claude-3-sonnet": ModelCapabilities(
                max_tokens=4096,
                cost_per_1k_tokens=0.003,
                avg_response_time=3.0,
                quality_score=0.90,
                supports_streaming=True,
                context_window=200000,
                specializations=["reasoning", "analysis", "writing"]
            ),
            
            "anthropic/claude-3-opus": ModelCapabilities(
                max_tokens=4096,
                cost_per_1k_tokens=0.015,
                avg_response_time=6.0,
                quality_score=0.98,
                supports_streaming=True,
                context_window=200000,
                specializations=["complex_reasoning", "critical_analysis"]
            ),
            
            # Embedding models
            "openai/text-embedding-3-small": ModelCapabilities(
                max_tokens=8191,
                cost_per_1k_tokens=0.00002,
                avg_response_time=0.5,
                quality_score=0.85,
                supports_streaming=False,
                context_window=8191,
                specializations=["embedding", "semantic_search"]
            ),
            
            "openai/text-embedding-3-large": ModelCapabilities(
                max_tokens=8191,
                cost_per_1k_tokens=0.00013,
                avg_response_time=1.0,
                quality_score=0.95,
                supports_streaming=False,
                context_window=8191,
                specializations=["embedding", "semantic_search", "high_quality"]
            ),
        })
        
        # Provider model mappings
        self.provider_models = {
            "openrouter": list(self.model_registry.keys())
        }
    
    def select_model(
        self, 
        requirements: TaskRequirements,
        available_providers: List[str],
        fallback_allowed: bool = True
    ) -> Tuple[str, str]:
        """
        Select the optimal model for given requirements.
        
        Args:
            requirements: Task requirements
            available_providers: List of available provider names
            fallback_allowed: Whether to allow fallback to suboptimal models
            
        Returns:
            Tuple of (provider_name, model_name)
            
        Raises:
            ValueError: If no suitable model is found
        """
        
        # Get candidate models from available providers
        candidate_models = []
        for provider in available_providers:
            if provider in self.provider_models:
                for model in self.provider_models[provider]:
                    candidate_models.append((provider, model))
        
        if not candidate_models:
            raise ValueError(f"No models available from providers: {available_providers}")
        
        # Score each model
        scored_models = []
        for provider, model in candidate_models:
            score = self._score_model(model, requirements)
            if score > 0:  # Only consider viable models
                scored_models.append((score, provider, model))
        
        if not scored_models:
            if fallback_allowed:
                logger.warning("No optimal models found, using fallback")
                return self._get_fallback_model(requirements, available_providers)
            else:
                raise ValueError("No suitable models found for requirements")
        
        # Sort by score (highest first) and return best match
        scored_models.sort(reverse=True)
        _, best_provider, best_model = scored_models[0]
        
        logger.info(f"Selected model: {best_model} from {best_provider} (score: {scored_models[0][0]:.3f})")
        return best_provider, best_model
    
    def _score_model(self, model: str, requirements: TaskRequirements) -> float:
        """
        Score a model based on how well it matches requirements.
        
        Returns a score from 0.0 to 1.0, where higher is better.
        """
        if model not in self.model_registry:
            return 0.0
        
        capabilities = self.model_registry[model]
        score = 0.0
        
        # Task type compatibility
        if requirements.task_type == TaskType.EMBEDDING:
            if "embedding" in capabilities.specializations:
                score += 0.4
            else:
                return 0.0  # Embedding models are required for embedding tasks
        else:
            if "embedding" in capabilities.specializations:
                return 0.0  # Don't use embedding models for generation tasks
            score += 0.2
        
        # Complexity matching
        complexity_scores = {
            TaskComplexity.LOW: 0.6 if capabilities.quality_score < 0.8 else 0.3,
            TaskComplexity.MEDIUM: 0.8 if 0.8 <= capabilities.quality_score < 0.9 else 0.5,
            TaskComplexity.HIGH: 0.9 if capabilities.quality_score >= 0.9 else 0.4,
            TaskComplexity.CRITICAL: 1.0 if capabilities.quality_score >= 0.95 else 0.2
        }
        score += 0.3 * complexity_scores.get(requirements.complexity, 0.5)
        
        # Speed requirement matching
        speed_scores = {
            SpeedRequirement.REAL_TIME: 1.0 if capabilities.avg_response_time <= 1.0 else 0.1,
            SpeedRequirement.FAST: 0.9 if capabilities.avg_response_time <= 5.0 else 0.3,
            SpeedRequirement.STANDARD: 0.7 if capabilities.avg_response_time <= 15.0 else 0.5,
            SpeedRequirement.BATCH: 0.5  # Speed doesn't matter for batch
        }
        score += 0.2 * speed_scores.get(requirements.speed_requirement, 0.5)
        
        # Cost consideration
        if requirements.max_cost_per_request:
            estimated_cost = capabilities.cost_per_1k_tokens * 2  # Assume ~2k tokens average
            if estimated_cost <= requirements.max_cost_per_request:
                score += 0.1
            else:
                score *= 0.5  # Penalize expensive models
        
        # Context length requirement
        if requirements.required_context_length:
            if capabilities.context_window >= requirements.required_context_length:
                score += 0.1
            else:
                return 0.0  # Hard requirement
        
        # Streaming requirement
        if requirements.streaming_required and not capabilities.supports_streaming:
            return 0.0  # Hard requirement
        
        # Specialization bonus
        if requirements.preferred_specializations:
            matching_specs = set(requirements.preferred_specializations) & set(capabilities.specializations)
            if matching_specs:
                score += 0.1 * len(matching_specs) / len(requirements.preferred_specializations)
        
        return min(score, 1.0)  # Cap at 1.0
    
    def _get_fallback_model(
        self, 
        requirements: TaskRequirements, 
        available_providers: List[str]
    ) -> Tuple[str, str]:
        """Get a fallback model when no optimal model is found."""
        
        # Default fallbacks by task type
        fallbacks = {
            TaskType.EMBEDDING: ("openrouter", "openai/text-embedding-3-small"),
            TaskType.TEXT_GENERATION: ("openrouter", "openai/gpt-3.5-turbo"),
            TaskType.INTENT_ANALYSIS: ("openrouter", "anthropic/claude-3-haiku"),
            TaskType.SCHEMA_ANALYSIS: ("openrouter", "openai/gpt-4-turbo"),
            TaskType.ENTITY_EXTRACTION: ("openrouter", "openai/gpt-3.5-turbo"),
            TaskType.DOCUMENT_SUMMARIZATION: ("openrouter", "anthropic/claude-3-sonnet"),
            TaskType.QUERY_GENERATION: ("openrouter", "openai/gpt-4-turbo"),
        }
        
        provider, model = fallbacks.get(requirements.task_type, ("openrouter", "openai/gpt-3.5-turbo"))
        
        if provider in available_providers:
            return provider, model
        
        # Last resort: first available model
        for provider in available_providers:
            if provider in self.provider_models and self.provider_models[provider]:
                return provider, self.provider_models[provider][0]
        
        raise ValueError("No fallback models available")
    
    def get_model_recommendations(
        self, 
        requirements: TaskRequirements,
        available_providers: List[str],
        top_k: int = 3
    ) -> List[Tuple[float, str, str]]:
        """
        Get top-k model recommendations with scores.
        
        Returns:
            List of (score, provider, model) tuples, sorted by score
        """
        candidate_models = []
        for provider in available_providers:
            if provider in self.provider_models:
                for model in self.provider_models[provider]:
                    score = self._score_model(model, requirements)
                    if score > 0:
                        candidate_models.append((score, provider, model))
        
        candidate_models.sort(reverse=True)
        return candidate_models[:top_k]
    
    def register_model(
        self, 
        model_name: str, 
        capabilities: ModelCapabilities,
        provider: str
    ):
        """Register a new model with its capabilities."""
        self.model_registry[model_name] = capabilities
        
        if provider not in self.provider_models:
            self.provider_models[provider] = []
        
        if model_name not in self.provider_models[provider]:
            self.provider_models[provider].append(model_name)
    
    def update_model_performance(
        self, 
        model_name: str, 
        avg_response_time: Optional[float] = None,
        quality_feedback: Optional[float] = None
    ):
        """Update model performance metrics based on real usage."""
        if model_name in self.model_registry:
            capabilities = self.model_registry[model_name]
            
            if avg_response_time is not None:
                # Exponential moving average
                capabilities.avg_response_time = (
                    0.8 * capabilities.avg_response_time + 0.2 * avg_response_time
                )
            
            if quality_feedback is not None:
                # Exponential moving average
                capabilities.quality_score = (
                    0.9 * capabilities.quality_score + 0.1 * quality_feedback
                )