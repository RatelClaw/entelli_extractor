"""
Intent and Sector Analysis for the Lightning Data Extractor System.

Analyzes user intent and sector context to configure appropriate extraction strategies
and validate intent-sector compatibility.
"""

import logging
from typing import Dict, Any, Optional, List, Set
from enum import Enum

from ..core.models import (
    ExtractionIntent,
    TargetSector,
    ExtractionContext,
    PerformanceRequirements
)
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class ExtractionStrategy(str, Enum):
    """Available extraction strategies."""
    PERSONA_FOCUSED = "persona_focused"
    KNOWLEDGE_GRAPH = "knowledge_graph"
    FINANCIAL_ANALYSIS = "financial_analysis"
    DOCUMENT_RAG = "document_rag"
    HYBRID = "hybrid"


class SectorConfiguration:
    """Configuration for sector-specific extraction strategies."""
    
    def __init__(
        self,
        sector: TargetSector,
        preferred_strategies: List[ExtractionStrategy],
        domain_keywords: List[str],
        validation_rules: Dict[str, Any],
        processing_hints: Dict[str, Any]
    ):
        self.sector = sector
        self.preferred_strategies = preferred_strategies
        self.domain_keywords = domain_keywords
        self.validation_rules = validation_rules
        self.processing_hints = processing_hints


class IntentAnalyzer:
    """
    Analyzes user intent and sector context for extraction optimization.
    
    Responsibilities:
    - Parse user intent and sector context (Requirements 2.3, 2.4, 2.5)
    - Build sector-specific extraction strategy configuration
    - Validate intent-sector compatibility with clear error messages
    - Parse natural language instructions into structured extraction rules
    """
    
    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize intent analyzer.
        
        Args:
            llm_provider: Optional LLM provider for natural language processing
        """
        self.llm_provider = llm_provider
        self._sector_configurations = self._initialize_sector_configurations()
        self._intent_compatibility_matrix = self._initialize_compatibility_matrix()
        
    def _initialize_sector_configurations(self) -> Dict[TargetSector, SectorConfiguration]:
        """Initialize sector-specific configurations."""
        return {
            TargetSector.HEALTHCARE: SectorConfiguration(
                sector=TargetSector.HEALTHCARE,
                preferred_strategies=[
                    ExtractionStrategy.PERSONA_FOCUSED,
                    ExtractionStrategy.DOCUMENT_RAG
                ],
                domain_keywords=[
                    "patient", "medical", "diagnosis", "treatment", "healthcare",
                    "clinical", "symptoms", "medication", "doctor", "hospital"
                ],
                validation_rules={
                    "pii_sensitivity": "high",
                    "data_retention": "strict",
                    "compliance_required": ["HIPAA"]
                },
                processing_hints={
                    "anonymization": True,
                    "medical_ner": True,
                    "structured_medical_data": True
                }
            ),
            
            TargetSector.FINANCE: SectorConfiguration(
                sector=TargetSector.FINANCE,
                preferred_strategies=[
                    ExtractionStrategy.FINANCIAL_ANALYSIS,
                    ExtractionStrategy.PERSONA_FOCUSED
                ],
                domain_keywords=[
                    "financial", "banking", "transaction", "account", "credit",
                    "investment", "portfolio", "risk", "compliance", "audit"
                ],
                validation_rules={
                    "pii_sensitivity": "high",
                    "data_retention": "regulated",
                    "compliance_required": ["PCI-DSS", "SOX"]
                },
                processing_hints={
                    "financial_calculations": True,
                    "risk_analysis": True,
                    "transaction_patterns": True
                }
            ),
            
            TargetSector.EDUCATION: SectorConfiguration(
                sector=TargetSector.EDUCATION,
                preferred_strategies=[
                    ExtractionStrategy.PERSONA_FOCUSED,
                    ExtractionStrategy.KNOWLEDGE_GRAPH
                ],
                domain_keywords=[
                    "student", "education", "learning", "course", "grade",
                    "academic", "curriculum", "assessment", "teacher", "school"
                ],
                validation_rules={
                    "pii_sensitivity": "medium",
                    "data_retention": "standard",
                    "compliance_required": ["FERPA"]
                },
                processing_hints={
                    "academic_performance": True,
                    "learning_analytics": True,
                    "educational_content": True
                }
            ),
            
            TargetSector.RETAIL: SectorConfiguration(
                sector=TargetSector.RETAIL,
                preferred_strategies=[
                    ExtractionStrategy.PERSONA_FOCUSED,
                    ExtractionStrategy.FINANCIAL_ANALYSIS
                ],
                domain_keywords=[
                    "customer", "purchase", "product", "sales", "retail",
                    "commerce", "inventory", "marketing", "brand", "shopping"
                ],
                validation_rules={
                    "pii_sensitivity": "medium",
                    "data_retention": "standard",
                    "compliance_required": ["GDPR", "CCPA"]
                },
                processing_hints={
                    "customer_behavior": True,
                    "purchase_patterns": True,
                    "product_analytics": True
                }
            ),
            
            TargetSector.TECHNOLOGY: SectorConfiguration(
                sector=TargetSector.TECHNOLOGY,
                preferred_strategies=[
                    ExtractionStrategy.KNOWLEDGE_GRAPH,
                    ExtractionStrategy.DOCUMENT_RAG
                ],
                domain_keywords=[
                    "technology", "software", "development", "system", "data",
                    "algorithm", "platform", "api", "infrastructure", "cloud"
                ],
                validation_rules={
                    "pii_sensitivity": "low",
                    "data_retention": "flexible",
                    "compliance_required": []
                },
                processing_hints={
                    "technical_documentation": True,
                    "system_relationships": True,
                    "code_analysis": True
                }
            ),
            
            TargetSector.GENERAL: SectorConfiguration(
                sector=TargetSector.GENERAL,
                preferred_strategies=[
                    ExtractionStrategy.HYBRID,
                    ExtractionStrategy.DOCUMENT_RAG
                ],
                domain_keywords=[],
                validation_rules={
                    "pii_sensitivity": "medium",
                    "data_retention": "standard",
                    "compliance_required": []
                },
                processing_hints={
                    "flexible_extraction": True,
                    "multi_domain": True
                }
            )
        }
    
    def _initialize_compatibility_matrix(self) -> Dict[ExtractionIntent, Set[TargetSector]]:
        """Initialize intent-sector compatibility matrix."""
        return {
            ExtractionIntent.PERSONA: {
                TargetSector.HEALTHCARE,
                TargetSector.FINANCE,
                TargetSector.EDUCATION,
                TargetSector.RETAIL,
                TargetSector.GENERAL
            },
            ExtractionIntent.KNOWLEDGE_GRAPH: {
                TargetSector.EDUCATION,
                TargetSector.TECHNOLOGY,
                TargetSector.HEALTHCARE,
                TargetSector.GENERAL
            },
            ExtractionIntent.FINANCIAL_ANALYSIS: {
                TargetSector.FINANCE,
                TargetSector.RETAIL,
                TargetSector.GENERAL
            },
            ExtractionIntent.DOCUMENT_RAG: {
                TargetSector.HEALTHCARE,
                TargetSector.TECHNOLOGY,
                TargetSector.EDUCATION,
                TargetSector.GENERAL
            },
            ExtractionIntent.CUSTOM: {
                # Custom intent is compatible with all sectors
                TargetSector.HEALTHCARE,
                TargetSector.FINANCE,
                TargetSector.EDUCATION,
                TargetSector.RETAIL,
                TargetSector.TECHNOLOGY,
                TargetSector.GENERAL
            }
        }
    
    async def analyze(
        self,
        intent: ExtractionIntent,
        sector: TargetSector,
        instructions: Optional[str] = None,
        output_schema: Optional[Dict[str, Any]] = None,
        optional_schema: Optional[Dict[str, Any]] = None,
        performance_requirements: Optional[PerformanceRequirements] = None,
        request_id: Optional[str] = None
    ) -> ExtractionContext:
        """
        Analyze intent and sector to create extraction context.
        
        Args:
            intent: Extraction intent type
            sector: Target sector context
            instructions: Optional natural language instructions
            output_schema: Required output schema
            optional_schema: Optional output schema
            performance_requirements: Performance requirements
            request_id: Request identifier
            
        Returns:
            ExtractionContext: Configured extraction context
            
        Raises:
            ValueError: If intent-sector combination is incompatible
            RuntimeError: If analysis fails
        """
        try:
            logger.info(f"Analyzing intent '{intent}' for sector '{sector}'")
            
            # Validate intent-sector compatibility (Requirement 2.4)
            self._validate_intent_sector_compatibility(intent, sector)
            
            # Get sector configuration (Requirement 2.3)
            sector_config = self._sector_configurations[sector]
            
            # Parse natural language instructions (Requirement 9.1, 9.2)
            parsed_instructions = await self._parse_instructions(
                instructions, intent, sector
            ) if instructions else {}
            
            # Create extraction context
            context = ExtractionContext(
                request_id=request_id or "unknown",
                intent=intent,
                sector=sector,
                instructions=instructions,
                output_schema=output_schema or {},
                optional_schema=optional_schema or {},
                performance_requirements=performance_requirements or PerformanceRequirements()
            )
            
            logger.info(
                f"Intent analysis completed for request {request_id} - "
                f"Strategy: {self._determine_strategy(intent, sector)}"
            )
            
            return context
            
        except Exception as e:
            logger.error(f"Intent analysis failed: {str(e)}")
            raise RuntimeError(f"Failed to analyze intent and sector: {str(e)}")
    
    def _validate_intent_sector_compatibility(
        self, 
        intent: ExtractionIntent, 
        sector: TargetSector
    ) -> None:
        """
        Validate intent-sector compatibility with clear error messages.
        
        Args:
            intent: Extraction intent
            sector: Target sector
            
        Raises:
            ValueError: If combination is incompatible
        """
        compatible_sectors = self._intent_compatibility_matrix.get(intent, set())
        
        if sector not in compatible_sectors:
            # Provide clear guidance on valid combinations
            valid_sectors = ", ".join([s.value for s in compatible_sectors])
            
            error_msg = (
                f"Intent '{intent.value}' is not compatible with sector '{sector.value}'. "
                f"Valid sectors for this intent are: {valid_sectors}. "
                f"Consider using 'custom' intent for non-standard combinations."
            )
            
            logger.error(error_msg)
            raise ValueError(error_msg)
    
    def _determine_strategy(
        self, 
        intent: ExtractionIntent, 
        sector: TargetSector
    ) -> ExtractionStrategy:
        """Determine optimal extraction strategy based on intent and sector."""
        sector_config = self._sector_configurations[sector]
        
        # Map intent to strategy
        intent_strategy_map = {
            ExtractionIntent.PERSONA: ExtractionStrategy.PERSONA_FOCUSED,
            ExtractionIntent.KNOWLEDGE_GRAPH: ExtractionStrategy.KNOWLEDGE_GRAPH,
            ExtractionIntent.FINANCIAL_ANALYSIS: ExtractionStrategy.FINANCIAL_ANALYSIS,
            ExtractionIntent.DOCUMENT_RAG: ExtractionStrategy.DOCUMENT_RAG,
            ExtractionIntent.CUSTOM: ExtractionStrategy.HYBRID
        }
        
        preferred_strategy = intent_strategy_map.get(intent, ExtractionStrategy.HYBRID)
        
        # Check if strategy is preferred for this sector
        if preferred_strategy in sector_config.preferred_strategies:
            return preferred_strategy
        
        # Fall back to sector's most preferred strategy
        return sector_config.preferred_strategies[0] if sector_config.preferred_strategies else ExtractionStrategy.HYBRID
    
    async def _parse_instructions(
        self,
        instructions: str,
        intent: ExtractionIntent,
        sector: TargetSector
    ) -> Dict[str, Any]:
        """
        Parse natural language instructions into structured extraction rules.
        
        Args:
            instructions: Natural language instructions
            intent: Extraction intent
            sector: Target sector
            
        Returns:
            Parsed instruction rules
        """
        if not self.llm_provider:
            # Basic keyword-based parsing without LLM
            return self._parse_instructions_basic(instructions, intent, sector)
        
        # Advanced parsing with LLM (future implementation)
        try:
            # This would use the LLM to parse complex instructions
            # For now, fall back to basic parsing
            return self._parse_instructions_basic(instructions, intent, sector)
        except Exception as e:
            logger.warning(f"LLM instruction parsing failed, using basic parsing: {e}")
            return self._parse_instructions_basic(instructions, intent, sector)
    
    def _parse_instructions_basic(
        self,
        instructions: str,
        intent: ExtractionIntent,
        sector: TargetSector
    ) -> Dict[str, Any]:
        """Basic keyword-based instruction parsing."""
        instructions_lower = instructions.lower()
        sector_config = self._sector_configurations[sector]
        
        parsed = {
            "priority_fields": [],
            "extraction_rules": [],
            "domain_focus": [],
            "quality_requirements": {}
        }
        
        # Extract priority indicators
        if "important" in instructions_lower or "priority" in instructions_lower:
            parsed["quality_requirements"]["high_confidence"] = True
        
        if "fast" in instructions_lower or "quick" in instructions_lower:
            parsed["quality_requirements"]["speed_optimized"] = True
        
        # Extract domain-specific keywords
        for keyword in sector_config.domain_keywords:
            if keyword.lower() in instructions_lower:
                parsed["domain_focus"].append(keyword)
        
        # Extract field-specific instructions
        field_indicators = ["extract", "find", "get", "identify", "analyze"]
        for indicator in field_indicators:
            if indicator in instructions_lower:
                # Simple extraction of what follows the indicator
                parts = instructions_lower.split(indicator)
                if len(parts) > 1:
                    parsed["extraction_rules"].append({
                        "action": indicator,
                        "target": parts[1].strip()[:100]  # Limit length
                    })
        
        return parsed
    
    def get_sector_configuration(self, sector: TargetSector) -> SectorConfiguration:
        """Get configuration for a specific sector."""
        return self._sector_configurations[sector]
    
    def get_compatible_sectors(self, intent: ExtractionIntent) -> Set[TargetSector]:
        """Get sectors compatible with given intent."""
        return self._intent_compatibility_matrix.get(intent, set())
    
    def get_supported_intents(self) -> List[ExtractionIntent]:
        """Get list of supported extraction intents."""
        return list(self._intent_compatibility_matrix.keys())