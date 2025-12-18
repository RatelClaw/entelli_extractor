"""
Core interfaces and abstract base classes following SOLID principles.

This module defines the fundamental contracts that all implementations must follow,
ensuring loose coupling and high cohesion throughout the system.
"""

from abc import ABC, abstractmethod
from typing import Any, AsyncIterator, Dict, List, Optional, Protocol
from .models import (
    ExtractionContext,
    ExtractionRequest,
    ExtractionResult,
    FieldResult,
    SynthesisResult,
)


# Import LLM Provider from dedicated module
# LLM Provider interface is now defined in llm.provider module


# Extraction Engine Interface
class BaseExtractor(ABC):
    """Abstract base class for extraction engines (Open/Closed Principle)."""
    
    @abstractmethod
    async def extract(self, context: ExtractionContext) -> AsyncIterator[FieldResult]:
        """Extract data based on context and intent."""
        pass
    
    @abstractmethod
    def supports_intent(self, intent: str) -> bool:
        """Check if extractor supports given intent."""
        pass


# Query Generation Interface
class QueryGenerator(Protocol):
    """Query generation interface for structured data extraction."""
    
    async def generate_queries(
        self,
        schema_analysis: Any,  # SchemaAnalysis from schema.models
        context: ExtractionContext
    ) -> List[Any]:  # List[OptimizedQuery] from query.models
        """Generate optimized queries for extraction."""
        ...


# Main Orchestrator Interface
class RequestOrchestrator(Protocol):
    """Main orchestrator interface (Single Responsibility Principle)."""
    
    async def process_request(
        self,
        request: ExtractionRequest
    ) -> AsyncIterator[ExtractionResult]:
        """Process extraction request with streaming results."""
        ...
    
    def generate_unique_id(self) -> str:
        """Generate unique request identifier."""
        ...