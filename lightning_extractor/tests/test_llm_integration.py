"""
Integration tests for LLM provider system.

Tests the complete LLM provider system including factory, model selector,
and OpenRouter provider integration.
"""

import pytest
from unittest.mock import MagicMock, patch

from lightning_extractor.core.config import Settings
from lightning_extractor.llm.factory import LLMProviderFactory
from lightning_extractor.llm.model_selector import TaskType, TaskComplexity, SpeedRequirement
from lightning_extractor.llm.openrouter_provider import OpenRouterProvider


@pytest.fixture
def mock_settings():
    """Create mock settings for testing."""
    settings = MagicMock(spec=Settings)
    settings.openrouter_api_key = "test-api-key"
    settings.openrouter_base_url = "https://openrouter.ai/api/v1"
    settings.app_name = "Test App"
    return settings


@pytest.fixture
def llm_factory(mock_settings):
    """Create LLM factory instance for testing."""
    return LLMProviderFactory(mock_settings)


class TestLLMIntegration:
    """Integration test cases for LLM provider system."""
    
    def test_factory_registers_openrouter_provider(self, llm_factory):
        """Test that factory automatically registers OpenRouter provider."""
        assert "openrouter" in llm_factory._providers
        assert llm_factory._providers["openrouter"] == OpenRouterProvider
    
    @pytest.mark.asyncio
    async def test_factory_creates_openrouter_provider(self, llm_factory):
        """Test that factory can create OpenRouter provider instance."""
        provider = await llm_factory.get_provider("openrouter")
        
        assert isinstance(provider, OpenRouterProvider)
        assert provider.provider_name == "openrouter"
        assert provider.is_available is True
    
    @pytest.mark.asyncio
    async def test_factory_gets_default_provider(self, llm_factory):
        """Test that factory returns OpenRouter as default provider."""
        provider = await llm_factory.get_provider()
        
        assert isinstance(provider, OpenRouterProvider)
        assert provider.provider_name == "openrouter"
    
    @pytest.mark.asyncio
    async def test_factory_lists_available_providers(self, llm_factory):
        """Test that factory lists OpenRouter as available provider."""
        available = await llm_factory.get_available_providers()
        
        assert "openrouter" in available
    
    @pytest.mark.asyncio
    async def test_model_selector_integration(self, llm_factory):
        """Test model selector integration with factory."""
        provider, model = await llm_factory.select_optimal_provider(
            task_type=TaskType.TEXT_GENERATION,
            complexity=TaskComplexity.MEDIUM,
            speed_requirement=SpeedRequirement.FAST
        )
        
        assert isinstance(provider, OpenRouterProvider)
        assert isinstance(model, str)
        assert len(model) > 0
    
    @pytest.mark.asyncio
    async def test_embedding_model_selection(self, llm_factory):
        """Test embedding model selection."""
        provider, model = await llm_factory.select_optimal_provider(
            task_type=TaskType.EMBEDDING,
            complexity=TaskComplexity.LOW,
            speed_requirement=SpeedRequirement.FAST
        )
        
        assert isinstance(provider, OpenRouterProvider)
        assert "embedding" in model.lower()
    
    @pytest.mark.asyncio
    async def test_intent_analysis_model_selection(self, llm_factory):
        """Test intent analysis model selection."""
        provider, model = await llm_factory.select_optimal_provider(
            task_type=TaskType.INTENT_ANALYSIS,
            complexity=TaskComplexity.LOW,
            speed_requirement=SpeedRequirement.REAL_TIME
        )
        
        assert isinstance(provider, OpenRouterProvider)
        assert isinstance(model, str)
    
    @pytest.mark.asyncio
    async def test_factory_health_check(self, llm_factory):
        """Test factory health check functionality."""
        health = await llm_factory.health_check()
        
        assert isinstance(health, dict)
        assert "openrouter" in health
        assert isinstance(health["openrouter"], bool)
    
    def test_model_selector_recommendations(self, llm_factory):
        """Test model selector recommendations."""
        from lightning_extractor.llm.model_selector import TaskRequirements
        
        requirements = TaskRequirements(
            task_type=TaskType.TEXT_GENERATION,
            complexity=TaskComplexity.HIGH,
            speed_requirement=SpeedRequirement.STANDARD
        )
        
        recommendations = llm_factory.model_selector.get_model_recommendations(
            requirements, ["openrouter"], top_k=3
        )
        
        assert isinstance(recommendations, list)
        assert len(recommendations) <= 3
        
        for score, provider, model in recommendations:
            assert isinstance(score, float)
            assert 0.0 <= score <= 1.0
            assert provider == "openrouter"
            assert isinstance(model, str)
    
    @pytest.mark.asyncio
    async def test_provider_caching(self, llm_factory):
        """Test that providers are cached correctly."""
        # Get provider twice
        provider1 = await llm_factory.get_provider("openrouter")
        provider2 = await llm_factory.get_provider("openrouter")
        
        # Should be the same instance (cached)
        assert provider1 is provider2
    
    def test_factory_clear_cache(self, llm_factory):
        """Test factory cache clearing."""
        # Add some cached data
        llm_factory._provider_instances["test"] = MagicMock()
        llm_factory._available_providers.append("test")
        
        # Clear cache
        llm_factory.clear_cache()
        
        # Should be empty
        assert len(llm_factory._provider_instances) == 0
        assert len(llm_factory._available_providers) == 0


if __name__ == "__main__":
    pytest.main([__file__])