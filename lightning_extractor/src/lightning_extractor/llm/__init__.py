"""
LLM Provider module for Lightning Data Extractor System.

This module provides abstractions and implementations for various LLM providers,
following the Strategy pattern and dependency injection principles.
"""

from .provider import LLMProvider
from .model_selector import ModelSelector, TaskComplexity, TaskType, SpeedRequirement
from .factory import LLMProviderFactory
from .openrouter_provider import OpenRouterProvider

__all__ = [
    "LLMProvider",
    "ModelSelector", 
    "TaskComplexity",
    "TaskType",
    "SpeedRequirement",
    "LLMProviderFactory",
    "OpenRouterProvider",
]