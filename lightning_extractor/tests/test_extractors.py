"""
Tests for multi-scenario extraction engines.

Tests the persona, knowledge graph, and financial extraction engines
to ensure they follow the BaseExtractor interface and provide correct functionality.
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
from datetime import datetime

from lightning_extractor.core.models import (
    ExtractionContext,
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements
)
from lightning_extractor.extractors import (
    PersonaExtractor,
    KnowledgeGraphExtractor,
    FinancialExtractor
)


class MockLLMProvider:
    """Mock LLM provider for testing."""
    
    async def generate(self, prompt: str) -> str:
        """Mock generate method."""
        if "persona" in prompt.lower():
            return "extracted_persona_data"
        elif "entity" in prompt.lower() or "knowledge" in prompt.lower():
            return '[{"name": "Test Entity", "type": "PERSON", "properties": {}}]'
        elif "financial" in prompt.lower() or "monetary" in prompt.lower():
            return '{"amount": 1000.0, "currency": "USD", "confidence": 0.8}'
        else:
            return "mock_response"


@pytest.fixture
def mock_llm_provider():
    """Fixture for mock LLM provider."""
    return MockLLMProvider()


@pytest.fixture
def extraction_context():
    """Fixture for extraction context."""
    return ExtractionContext(
        request_id="test-123",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.GENERAL,
        instructions="Test extraction",
        output_schema={
            "age": {"type": "integer"},
            "name": {"type": "string"},
            "preferences": {"type": "object"}
        },
        performance_requirements=PerformanceRequirements()
    )


class TestPersonaExtractor:
    """Test cases for PersonaExtractor."""
    
    def test_supports_intent(self, mock_llm_provider):
        """Test intent support validation."""
        extractor = PersonaExtractor(mock_llm_provider)
        
        assert extractor.supports_intent("persona") is True
        assert extractor.supports_intent("knowledge_graph") is False
        assert extractor.supports_intent("invalid") is False
    
    @pytest.mark.asyncio
    async def test_extract_persona_data(self, mock_llm_provider, extraction_context):
        """Test persona data extraction."""
        extractor = PersonaExtractor(mock_llm_provider)
        
        results = []
        async for result in extractor.extract(extraction_context):
            results.append(result)
        
        # Should have results for each field in output schema
        assert len(results) >= 1
        
        # Check result structure
        for result in results:
            assert hasattr(result, 'field_name')
            assert hasattr(result, 'data')
            assert hasattr(result, 'confidence')
            assert hasattr(result, 'source')
            assert 0.0 <= result.confidence <= 1.0
    
    @pytest.mark.asyncio
    async def test_extract_with_wrong_intent(self, mock_llm_provider):
        """Test extraction with unsupported intent."""
        extractor = PersonaExtractor(mock_llm_provider)
        
        context = ExtractionContext(
            request_id="test-123",
            intent=ExtractionIntent.KNOWLEDGE_GRAPH,  # Wrong intent
            sector=TargetSector.GENERAL,
            output_schema={"test": {"type": "string"}},
            performance_requirements=PerformanceRequirements()
        )
        
        with pytest.raises(ValueError, match="does not support intent"):
            async for _ in extractor.extract(context):
                pass


class TestKnowledgeGraphExtractor:
    """Test cases for KnowledgeGraphExtractor."""
    
    def test_supports_intent(self, mock_llm_provider):
        """Test intent support validation."""
        extractor = KnowledgeGraphExtractor(mock_llm_provider)
        
        assert extractor.supports_intent("knowledge_graph") is True
        assert extractor.supports_intent("persona") is False
        assert extractor.supports_intent("invalid") is False
    
    @pytest.mark.asyncio
    async def test_extract_knowledge_graph(self, mock_llm_provider):
        """Test knowledge graph extraction."""
        extractor = KnowledgeGraphExtractor(mock_llm_provider)
        
        context = ExtractionContext(
            request_id="test-123",
            intent=ExtractionIntent.KNOWLEDGE_GRAPH,
            sector=TargetSector.GENERAL,
            output_schema={
                "entities": {"type": "array"},
                "relationships": {"type": "array"}
            },
            performance_requirements=PerformanceRequirements()
        )
        
        results = []
        async for result in extractor.extract(context):
            results.append(result)
        
        # Should have results for entities and relationships
        assert len(results) >= 1
        
        # Check result structure
        for result in results:
            assert hasattr(result, 'field_name')
            assert hasattr(result, 'data')
            assert hasattr(result, 'confidence')
            assert hasattr(result, 'source')
            assert "knowledge_graph" in result.source


class TestFinancialExtractor:
    """Test cases for FinancialExtractor."""
    
    def test_supports_intent(self, mock_llm_provider):
        """Test intent support validation."""
        extractor = FinancialExtractor(mock_llm_provider)
        
        assert extractor.supports_intent("financial_analysis") is True
        assert extractor.supports_intent("persona") is False
        assert extractor.supports_intent("invalid") is False
    
    @pytest.mark.asyncio
    async def test_extract_financial_data(self, mock_llm_provider):
        """Test financial data extraction."""
        extractor = FinancialExtractor(mock_llm_provider)
        
        context = ExtractionContext(
            request_id="test-123",
            intent=ExtractionIntent.FINANCIAL_ANALYSIS,
            sector=TargetSector.FINANCE,
            output_schema={
                "revenue": {"type": "number"},
                "profit_margin": {"type": "number"},
                "risk_score": {"type": "number"}
            },
            performance_requirements=PerformanceRequirements()
        )
        
        results = []
        async for result in extractor.extract(context):
            results.append(result)
        
        # Should have results for financial fields
        assert len(results) >= 1
        
        # Check result structure
        for result in results:
            assert hasattr(result, 'field_name')
            assert hasattr(result, 'data')
            assert hasattr(result, 'confidence')
            assert hasattr(result, 'source')
            assert "financial" in result.source
    
    def test_categorize_financial_fields(self, mock_llm_provider):
        """Test financial field categorization."""
        extractor = FinancialExtractor(mock_llm_provider)
        
        output_schema = {
            "revenue": {"type": "number"},
            "transaction_id": {"type": "string"},
            "risk_score": {"type": "number"},
            "profit_ratio": {"type": "number"}
        }
        
        categories = extractor._categorize_financial_fields(output_schema)
        
        assert "revenue" in categories["monetary"]
        assert "transaction_id" in categories["transactions"]
        assert "risk_score" in categories["risk"]
        assert "profit_ratio" in categories["calculations"]


class TestExtractorIntegration:
    """Integration tests for all extractors."""
    
    @pytest.mark.asyncio
    async def test_all_extractors_implement_interface(self, mock_llm_provider):
        """Test that all extractors properly implement BaseExtractor interface."""
        extractors = [
            PersonaExtractor(mock_llm_provider),
            KnowledgeGraphExtractor(mock_llm_provider),
            FinancialExtractor(mock_llm_provider)
        ]
        
        for extractor in extractors:
            # Check interface methods exist
            assert hasattr(extractor, 'extract')
            assert hasattr(extractor, 'supports_intent')
            
            # Check methods are callable
            assert callable(extractor.extract)
            assert callable(extractor.supports_intent)
            
            # Test supports_intent returns boolean
            result = extractor.supports_intent("test")
            assert isinstance(result, bool)
    
    def test_extractor_intent_exclusivity(self, mock_llm_provider):
        """Test that extractors support mutually exclusive intents."""
        persona_extractor = PersonaExtractor(mock_llm_provider)
        kg_extractor = KnowledgeGraphExtractor(mock_llm_provider)
        financial_extractor = FinancialExtractor(mock_llm_provider)
        
        # Each extractor should support only its intended intent
        assert persona_extractor.supports_intent("persona") is True
        assert persona_extractor.supports_intent("knowledge_graph") is False
        assert persona_extractor.supports_intent("financial_analysis") is False
        
        assert kg_extractor.supports_intent("knowledge_graph") is True
        assert kg_extractor.supports_intent("persona") is False
        assert kg_extractor.supports_intent("financial_analysis") is False
        
        assert financial_extractor.supports_intent("financial_analysis") is True
        assert financial_extractor.supports_intent("persona") is False
        assert financial_extractor.supports_intent("knowledge_graph") is False