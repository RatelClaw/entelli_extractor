"""
Dependency Injection Container for Lightning Data Extractor System.

Implements the Dependency Inversion Principle by providing a centralized
container for managing dependencies and their lifecycles.
"""

from dependency_injector import containers, providers

from .config import Settings
from ..llm.factory import LLMProviderFactory
from ..llm.model_selector import ModelSelector
from ..orchestrator.request_orchestrator import RequestOrchestratorImpl
from ..orchestrator.intent_analyzer import IntentAnalyzer
from ..orchestrator.pipeline_factory import PipelineFactory
from ..orchestrator.stream_manager import StreamManager


class Container(containers.DeclarativeContainer):
    """Main dependency injection container."""
    
    # Configuration
    config = providers.Configuration()
    settings = providers.Singleton(Settings)
    
    # LLM Components
    model_selector = providers.Singleton(ModelSelector)
    llm_factory = providers.Singleton(
        LLMProviderFactory,
        settings=settings
    )
    
    # Orchestration Components
    intent_analyzer = providers.Singleton(IntentAnalyzer)
    pipeline_factory = providers.Singleton(PipelineFactory)
    stream_manager = providers.Singleton(StreamManager)
    
    # Main Orchestrator
    request_orchestrator = providers.Singleton(
        RequestOrchestratorImpl,
        intent_analyzer=intent_analyzer,
        pipeline_factory=pipeline_factory,
        stream_manager=stream_manager
    )


# Global container instance
container = Container()


def configure_container(config_dict: dict) -> None:
    """Configure the container with settings."""
    container.config.from_dict(config_dict)