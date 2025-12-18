"""
Tests for the Intent Analyzer implementation.

Tests intent and sector analysis, compatibility validation, and instruction parsing.
"""

import pytest
from unittest.mock import Mock

from lightning_extractor.core.models import (
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements
)
from lightning_extractor.orchestrator.intent_analyzer import IntentAnalyzer, SectorConfiguration


class TestIntentAnalyzer:
    """Test cases for IntentAnalyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create intent analyzer instance."""
        return IntentAnalyzer()
    
    def test_initialization(self, analyzer):
        """Test analyzer initialization."""
        assert analyzer is not None
        assert analyzer._sector_configurations is not None
        assert analyzer._intent_compatibility_matrix is not None
        
        # Should have configurations for all sectors
        for sector in TargetSector:
            assert sector in analyzer._sector_configurations
    
    def test_get_sector_configuration(self, analyzer):
        """Test getting sector configuration."""
        config = analyzer.get_sector_configuration(TargetSector.HEALTHCARE)
        
        assert isinstance(config, SectorConfiguration)
        assert config.sector == TargetSector.HEALTHCARE
        assert isinstance(config.preferred_strategies, list)
        assert isinstance(config.domain_keywords, list)
        assert isinstance(config.validation_rules, dict)
        assert isinstance(config.processing_hints, dict)
    
    def test_get_compatible_sectors(self, analyzer):
        """Test getting compatible sectors for intent."""
        # Persona should be compatible with most sectors
        persona_sectors = analyzer.get_compatible_sectors(ExtractionIntent.PERSONA)
        assert TargetSector.HEALTHCARE in persona_sectors
        assert TargetSector.FINANCE in persona_sectors
        assert TargetSector.GENERAL in persona_sectors
        
        # Financial analysis should be more limited
        financial_sectors = analyzer.get_compatible_sectors(ExtractionIntent.FINANCIAL_ANALYSIS)
        assert TargetSector.FINANCE in financial_sectors
        assert TargetSector.HEALTHCARE not in financial_sectors
    
    def test_get_supported_intents(self, analyzer):
        """Test getting supported intents."""
        intents = analyzer.get_supported_intents()
        
        assert ExtractionIntent.PERSONA in intents
        assert ExtractionIntent.KNOWLEDGE_GRAPH in intents
        assert ExtractionIntent.FINANCIAL_ANALYSIS in intents
        assert ExtractionIntent.DOCUMENT_RAG in intents
        assert ExtractionIntent.CUSTOM in intents
    
    @pytest.mark.asyncio
    async def test_analyze_valid_combination(self, analyzer):
        """Test analysis with valid intent-sector combination."""
        context = await analyzer.analyze(
            intent=ExtractionIntent.PERSONA,
            sector=TargetSector.HEALTHCARE,
            instructions="Extract patient demographics",
            output_schema={"name": "string", "age": "integer"},
            request_id="test-123"
        )
        
        assert context.request_id == "test-123"
        assert context.intent == ExtractionIntent.PERSONA
        assert context.sector == TargetSector.HEALTHCARE
        assert context.instructions == "Extract patient demographics"
        assert context.output_schema == {"name": "string", "age": "integer"}
    
    @pytest.mark.asyncio
    async def test_analyze_invalid_combination(self, analyzer):
        """Test analysis with invalid intent-sector combination."""
        with pytest.raises(RuntimeError) as exc_info:
            await analyzer.analyze(
                intent=ExtractionIntent.FINANCIAL_ANALYSIS,
                sector=TargetSector.EDUCATION,  # Not compatible
                output_schema={"revenue": "float"},
                request_id="test-456"
            )
        
        error_msg = str(exc_info.value)
        assert "not compatible" in error_msg.lower()
        assert "financial_analysis" in error_msg.lower()
        assert "education" in error_msg.lower()
    
    @pytest.mark.asyncio
    async def test_analyze_with_performance_requirements(self, analyzer):
        """Test analysis with custom performance requirements."""
        perf_req = PerformanceRequirements(
            max_processing_time=5,
            streaming_enabled=False,
            quality_threshold=0.9
        )
        
        context = await analyzer.analyze(
            intent=ExtractionIntent.PERSONA,
            sector=TargetSector.GENERAL,
            output_schema={"name": "string"},
            performance_requirements=perf_req,
            request_id="test-789"
        )
        
        assert context.performance_requirements.max_processing_time == 5
        assert context.performance_requirements.streaming_enabled == False
        assert context.performance_requirements.quality_threshold == 0.9
    
    def test_validate_intent_sector_compatibility_valid(self, analyzer):
        """Test compatibility validation for valid combinations."""
        # These should not raise exceptions
        analyzer._validate_intent_sector_compatibility(
            ExtractionIntent.PERSONA, TargetSector.HEALTHCARE
        )
        analyzer._validate_intent_sector_compatibility(
            ExtractionIntent.FINANCIAL_ANALYSIS, TargetSector.FINANCE
        )
        analyzer._validate_intent_sector_compatibility(
            ExtractionIntent.CUSTOM, TargetSector.TECHNOLOGY
        )
    
    def test_validate_intent_sector_compatibility_invalid(self, analyzer):
        """Test compatibility validation for invalid combinations."""
        with pytest.raises(ValueError):
            analyzer._validate_intent_sector_compatibility(
                ExtractionIntent.FINANCIAL_ANALYSIS, TargetSector.EDUCATION
            )
    
    def test_determine_strategy(self, analyzer):
        """Test strategy determination based on intent and sector."""
        from lightning_extractor.orchestrator.intent_analyzer import ExtractionStrategy
        
        # Persona intent should map to persona strategy
        strategy = analyzer._determine_strategy(
            ExtractionIntent.PERSONA, TargetSector.HEALTHCARE
        )
        assert strategy == ExtractionStrategy.PERSONA_FOCUSED
        
        # Financial intent should map to financial strategy
        strategy = analyzer._determine_strategy(
            ExtractionIntent.FINANCIAL_ANALYSIS, TargetSector.FINANCE
        )
        assert strategy == ExtractionStrategy.FINANCIAL_ANALYSIS
        
        # Custom intent should map to hybrid strategy
        strategy = analyzer._determine_strategy(
            ExtractionIntent.CUSTOM, TargetSector.GENERAL
        )
        assert strategy == ExtractionStrategy.HYBRID
    
    def test_parse_instructions_basic(self, analyzer):
        """Test basic instruction parsing without LLM."""
        instructions = "Extract important patient information quickly, find demographics"
        
        parsed = analyzer._parse_instructions_basic(
            instructions,
            ExtractionIntent.PERSONA,
            TargetSector.HEALTHCARE
        )
        
        assert isinstance(parsed, dict)
        assert "priority_fields" in parsed
        assert "extraction_rules" in parsed
        assert "domain_focus" in parsed
        assert "quality_requirements" in parsed
        
        # Should detect quality requirements
        assert parsed["quality_requirements"].get("high_confidence") == True
        assert parsed["quality_requirements"].get("speed_optimized") == True
        
        # Should detect domain keywords
        assert "patient" in parsed["domain_focus"]
        
        # Should detect extraction rules
        assert len(parsed["extraction_rules"]) > 0
        assert any(rule["action"] == "extract" for rule in parsed["extraction_rules"])
    
    @pytest.mark.asyncio
    async def test_parse_instructions_with_llm_fallback(self, analyzer):
        """Test instruction parsing with LLM fallback to basic parsing."""
        # Set up mock LLM provider that fails
        mock_llm = Mock()
        mock_llm.generate = Mock(side_effect=Exception("LLM failed"))
        analyzer.llm_provider = mock_llm
        
        instructions = "Extract financial data with high accuracy"
        
        parsed = await analyzer._parse_instructions(
            instructions,
            ExtractionIntent.FINANCIAL_ANALYSIS,
            TargetSector.FINANCE
        )
        
        # Should fall back to basic parsing
        assert isinstance(parsed, dict)
        assert "quality_requirements" in parsed
        assert "extraction_rules" in parsed


class TestSectorConfiguration:
    """Test cases for SectorConfiguration."""
    
    def test_healthcare_configuration(self):
        """Test healthcare sector configuration."""
        analyzer = IntentAnalyzer()
        config = analyzer.get_sector_configuration(TargetSector.HEALTHCARE)
        
        assert config.sector == TargetSector.HEALTHCARE
        assert "patient" in config.domain_keywords
        assert "medical" in config.domain_keywords
        assert config.validation_rules["pii_sensitivity"] == "high"
        assert "HIPAA" in config.validation_rules["compliance_required"]
        assert config.processing_hints["anonymization"] == True
    
    def test_finance_configuration(self):
        """Test finance sector configuration."""
        analyzer = IntentAnalyzer()
        config = analyzer.get_sector_configuration(TargetSector.FINANCE)
        
        assert config.sector == TargetSector.FINANCE
        assert "financial" in config.domain_keywords
        assert "banking" in config.domain_keywords
        assert config.validation_rules["pii_sensitivity"] == "high"
        assert "PCI-DSS" in config.validation_rules["compliance_required"]
        assert config.processing_hints["financial_calculations"] == True
    
    def test_general_configuration(self):
        """Test general sector configuration."""
        analyzer = IntentAnalyzer()
        config = analyzer.get_sector_configuration(TargetSector.GENERAL)
        
        assert config.sector == TargetSector.GENERAL
        assert len(config.domain_keywords) == 0  # General has no specific keywords
        assert config.validation_rules["pii_sensitivity"] == "medium"
        assert len(config.validation_rules["compliance_required"]) == 0
        assert config.processing_hints["flexible_extraction"] == True