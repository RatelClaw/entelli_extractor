"""
LLM Provider Factory for dependency injection.

Implements the Factory pattern to create and manage LLM provider instances
based on configuration and availability.
"""

from typing import Dict, List, Optional, Type
import logging
from ..core.config import Settings
from .provider import LLMProvider, LLMProviderError
from .model_selector import ModelSelector
from .openrouter_provider import OpenRouterProvider

logger = logging.getLogger(__name__)


class LLMProviderFactory:
    """
    Factory for creating and managing LLM provider instances.
    
    Implements the Factory pattern with provider registration and
    intelligent provider selection based on availability and requirements.
    """
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.model_selector = ModelSelector()
        self._providers: Dict[str, Type[LLMProvider]] = {}
        self._provider_instances: Dict[str, LLMProvider] = {}
        self._available_providers: List[str] = []
        
        # Register default providers
        self._register_default_providers()
        
    def register_provider(self, name: str, provider_class: Type[LLMProvider]):
        """
        Register a new LLM provider class.
        
        Args:
            name: Provider name (e.g., "openrouter", "local")
            provider_class: Provider class that implements LLMProvider
        """
        self._providers[name] = provider_class
        logger.info(f"Registered LLM provider: {name}")
    
    async def get_provider(self, name: Optional[str] = None) -> LLMProvider:
        """
        Get a provider instance by name.
        
        Args:
            name: Provider name. If None, returns the default provider.
            
        Returns:
            LLM provider instance
            
        Raises:
            LLMProviderError: If provider is not available or not registered
        """
        if name is None:
            name = await self._get_default_provider()
        
        if name not in self._providers:
            raise LLMProviderError(
                f"Provider '{name}' is not registered", 
                provider=name
            )
        
        # Return cached instance if available
        if name in self._provider_instances:
            provider = self._provider_instances[name]
            if provider.is_available:
                return provider
            else:
                # Remove unavailable provider from cache
                del self._provider_instances[name]
                if name in self._available_providers:
                    self._available_providers.remove(name)
        
        # Create new instance
        try:
            provider_class = self._providers[name]
            provider = provider_class(self.settings)
            
            # Verify provider is available
            if not provider.is_available:
                raise LLMProviderError(
                    f"Provider '{name}' is not available or not configured properly",
                    provider=name
                )
            
            # Cache the instance
            self._provider_instances[name] = provider
            if name not in self._available_providers:
                self._available_providers.append(name)
            
            logger.info(f"Created LLM provider instance: {name}")
            return provider
            
        except Exception as e:
            logger.error(f"Failed to create provider '{name}': {e}")
            raise LLMProviderError(
                f"Failed to create provider '{name}': {str(e)}",
                provider=name
            )
    
    async def get_available_providers(self) -> List[str]:
        """
        Get list of available provider names.
        
        Returns:
            List of provider names that are available and configured
        """
        available = []
        
        for name, provider_class in self._providers.items():
            try:
                if name in self._provider_instances:
                    # Check cached instance
                    if self._provider_instances[name].is_available:
                        available.append(name)
                else:
                    # Test create instance
                    provider = provider_class(self.settings)
                    if provider.is_available:
                        available.append(name)
                        # Cache for future use
                        self._provider_instances[name] = provider
            except Exception as e:
                logger.debug(f"Provider '{name}' not available: {e}")
                continue
        
        self._available_providers = available
        return available.copy()
    
    async def _get_default_provider(self) -> str:
        """Get the default provider name."""
        available = await self.get_available_providers()
        
        if not available:
            raise LLMProviderError(
                "No LLM providers are available",
                provider="factory"
            )
        
        # Prefer OpenRouter if available
        if "openrouter" in available:
            return "openrouter"
        
        # Return first available provider
        return available[0]
    
    async def select_optimal_provider(
        self,
        task_type: str,
        complexity: str = "medium",
        speed_requirement: str = "standard"
    ) -> tuple[LLMProvider, str]:
        """
        Select the optimal provider and model for a specific task.
        
        Args:
            task_type: Type of task (from TaskType enum)
            complexity: Task complexity level
            speed_requirement: Speed requirement level
            
        Returns:
            Tuple of (provider_instance, model_name)
        """
        from .model_selector import TaskRequirements, TaskType, TaskComplexity, SpeedRequirement
        
        # Convert string parameters to enums
        try:
            task_type_enum = TaskType(task_type)
            complexity_enum = TaskComplexity(complexity)
            speed_enum = SpeedRequirement(speed_requirement)
        except ValueError as e:
            raise LLMProviderError(f"Invalid parameter: {e}", provider="factory")
        
        # Create task requirements
        requirements = TaskRequirements(
            task_type=task_type_enum,
            complexity=complexity_enum,
            speed_requirement=speed_enum
        )
        
        # Get available providers
        available_providers = await self.get_available_providers()
        
        if not available_providers:
            raise LLMProviderError(
                "No LLM providers are available",
                provider="factory"
            )
        
        # Select optimal model
        try:
            provider_name, model_name = self.model_selector.select_model(
                requirements, available_providers
            )
            
            provider = await self.get_provider(provider_name)
            return provider, model_name
            
        except Exception as e:
            logger.error(f"Failed to select optimal provider: {e}")
            # Fallback to default provider
            provider = await self.get_provider()
            # Use a default model
            available_models = provider.get_available_models()
            if available_models:
                # Get first available generation model
                for category, models in available_models.items():
                    if category != "embedding" and models:
                        return provider, models[0]
            
            raise LLMProviderError(
                "Failed to select optimal provider and no fallback available",
                provider="factory"
            )
    
    def get_model_selector(self) -> ModelSelector:
        """Get the model selector instance."""
        return self.model_selector
    
    async def health_check(self) -> Dict[str, bool]:
        """
        Perform health check on all registered providers.
        
        Returns:
            Dictionary mapping provider names to their health status
        """
        health_status = {}
        
        for name in self._providers.keys():
            try:
                provider = await self.get_provider(name)
                health_status[name] = provider.is_available
            except Exception:
                health_status[name] = False
        
        return health_status
    
    def clear_cache(self):
        """Clear all cached provider instances."""
        self._provider_instances.clear()
        self._available_providers.clear()
        logger.info("Cleared LLM provider cache")
    
    def _register_default_providers(self):
        """Register default LLM providers."""
        self.register_provider("openrouter", OpenRouterProvider)


# Global factory instance (will be configured by container)
_factory_instance: Optional[LLMProviderFactory] = None


def get_llm_factory() -> LLMProviderFactory:
    """Get the global LLM factory instance."""
    if _factory_instance is None:
        raise RuntimeError("LLM factory not initialized. Call configure_llm_factory() first.")
    return _factory_instance


def configure_llm_factory(settings: Settings) -> LLMProviderFactory:
    """Configure the global LLM factory instance."""
    global _factory_instance
    _factory_instance = LLMProviderFactory(settings)
    return _factory_instance