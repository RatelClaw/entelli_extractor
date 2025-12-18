"""
Persona extraction engine focused on demographic, behavioral, and preference data.

This extractor specializes in extracting comprehensive persona information from
multiple data sources, deriving complex attributes through cross-source analysis.
"""

import asyncio
import logging
from typing import Any, AsyncIterator, Dict, List, Optional, Set
from datetime import datetime

from ..core.interfaces import BaseExtractor
from ..core.models import (
    ExtractionContext,
    ExtractionIntent,
    FieldResult,
    SourceType
)
from ..llm.provider import LLMProvider

logger = logging.getLogger(__name__)


class PersonaExtractor(BaseExtractor):
    """
    Extraction engine specialized for persona data extraction.
    
    Focuses on demographic, behavioral, and preference data extraction
    with cross-source entity derivation and confidence scoring.
    """
    
    # Persona-specific field categories
    DEMOGRAPHIC_FIELDS = {
        'age', 'gender', 'location', 'occupation', 'education', 'income',
        'marital_status', 'family_size', 'ethnicity', 'language'
    }
    
    BEHAVIORAL_FIELDS = {
        'purchase_behavior', 'online_activity', 'social_media_usage',
        'communication_preferences', 'decision_making_style', 'lifestyle',
        'hobbies', 'interests', 'brand_loyalty', 'shopping_frequency'
    }
    
    PREFERENCE_FIELDS = {
        'product_preferences', 'brand_preferences', 'channel_preferences',
        'content_preferences', 'communication_style', 'values', 'motivations',
        'pain_points', 'goals', 'priorities'
    }
    
    def __init__(self, llm_provider: LLMProvider):
        """Initialize persona extractor with LLM provider."""
        self.llm_provider = llm_provider
        self.supported_intents = {ExtractionIntent.PERSONA}
        
    def supports_intent(self, intent: str) -> bool:
        """Check if extractor supports given intent."""
        try:
            if isinstance(intent, str):
                intent_enum = ExtractionIntent(intent)
            else:
                intent_enum = intent
            return intent_enum in self.supported_intents
        except ValueError:
            return False
    
    async def extract(self, context: ExtractionContext) -> AsyncIterator[FieldResult]:
        """
        Extract persona data based on context and available sources.
        
        Args:
            context: Extraction context with intent, schema, and requirements
            
        Yields:
            FieldResult: Individual field extraction results with confidence scores
        """
        logger.info(f"Starting persona extraction for request {context.request_id}")
        
        if not self.supports_intent(context.intent):
            raise ValueError(f"PersonaExtractor does not support intent: {context.intent}")
        
        # Categorize output fields by persona type
        field_categories = self._categorize_output_fields(context.output_schema)
        
        # Extract from each category with specialized logic
        async for result in self._extract_demographic_data(context, field_categories['demographic']):
            yield result
            
        async for result in self._extract_behavioral_data(context, field_categories['behavioral']):
            yield result
            
        async for result in self._extract_preference_data(context, field_categories['preference']):
            yield result
            
        # Derive complex attributes from cross-source analysis
        async for result in self._derive_complex_attributes(context, field_categories['complex']):
            yield result
    
    def _categorize_output_fields(self, output_schema: Dict[str, Any]) -> Dict[str, List[str]]:
        """Categorize output fields by persona data type."""
        categories = {
            'demographic': [],
            'behavioral': [],
            'preference': [],
            'complex': []
        }
        
        for field_name in output_schema.keys():
            field_lower = field_name.lower()
            
            if any(demo_field in field_lower for demo_field in self.DEMOGRAPHIC_FIELDS):
                categories['demographic'].append(field_name)
            elif any(behav_field in field_lower for behav_field in self.BEHAVIORAL_FIELDS):
                categories['behavioral'].append(field_name)
            elif any(pref_field in field_lower for pref_field in self.PREFERENCE_FIELDS):
                categories['preference'].append(field_name)
            else:
                # Complex fields require cross-source derivation
                categories['complex'].append(field_name)
        
        return categories
    
    async def _extract_demographic_data(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract demographic information with high confidence from structured sources."""
        if not field_names:
            return
            
        logger.debug(f"Extracting demographic fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            # Try structured sources first (highest confidence)
            result = await self._extract_from_structured_sources(
                field_name, field_spec, context, source_priority='demographic'
            )
            
            if result:
                yield result
                continue
            
            # Fall back to unstructured sources
            result = await self._extract_from_unstructured_sources(
                field_name, field_spec, context, extraction_type='demographic'
            )
            
            if result:
                yield result
            else:
                # Return null result with low confidence
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="persona_extractor_demographic",
                    error=f"Could not extract demographic field: {field_name}"
                )
    
    async def _extract_behavioral_data(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract behavioral patterns from activity logs and transaction data."""
        if not field_names:
            return
            
        logger.debug(f"Extracting behavioral fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            # Behavioral data often comes from chat/activity logs
            result = await self._extract_from_chat_sources(
                field_name, field_spec, context, analysis_type='behavioral'
            )
            
            if result:
                yield result
                continue
            
            # Try structured transaction/activity data
            result = await self._extract_from_structured_sources(
                field_name, field_spec, context, source_priority='behavioral'
            )
            
            if result:
                yield result
            else:
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="persona_extractor_behavioral",
                    error=f"Could not extract behavioral field: {field_name}"
                )
    
    async def _extract_preference_data(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Extract preferences from surveys, reviews, and interaction data."""
        if not field_names:
            return
            
        logger.debug(f"Extracting preference fields: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            # Preferences often require NLP analysis of unstructured text
            result = await self._extract_from_unstructured_sources(
                field_name, field_spec, context, extraction_type='preference'
            )
            
            if result:
                yield result
                continue
            
            # Check chat sources for preference expressions
            result = await self._extract_from_chat_sources(
                field_name, field_spec, context, analysis_type='preference'
            )
            
            if result:
                yield result
            else:
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="persona_extractor_preference",
                    error=f"Could not extract preference field: {field_name}"
                )
    
    async def _derive_complex_attributes(
        self, 
        context: ExtractionContext, 
        field_names: List[str]
    ) -> AsyncIterator[FieldResult]:
        """Derive complex persona attributes through cross-source analysis."""
        if not field_names:
            return
            
        logger.debug(f"Deriving complex attributes: {field_names}")
        
        for field_name in field_names:
            field_spec = context.output_schema.get(field_name, {})
            
            # Use LLM to derive complex attributes from multiple sources
            prompt = self._build_derivation_prompt(field_name, field_spec, context)
            
            try:
                derived_value = await self.llm_provider.generate(prompt)
                
                # Calculate confidence based on source diversity and quality
                confidence = self._calculate_derivation_confidence(field_name, context)
                
                yield FieldResult(
                    field_name=field_name,
                    data=derived_value,
                    confidence=confidence,
                    source="persona_extractor_derived",
                    metadata={
                        'derivation_method': 'cross_source_analysis',
                        'sources_analyzed': self._get_available_sources(context)
                    }
                )
                
            except Exception as e:
                logger.error(f"Failed to derive complex attribute {field_name}: {e}")
                yield FieldResult(
                    field_name=field_name,
                    data=None,
                    confidence=0.0,
                    source="persona_extractor_derived",
                    error=f"Derivation failed: {str(e)}"
                )
    
    async def _extract_from_structured_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext,
        source_priority: str
    ) -> Optional[FieldResult]:
        """Extract field from structured data sources."""
        # This would integrate with the structured data pipeline
        # For now, return a placeholder implementation
        
        # In a real implementation, this would:
        # 1. Query structured sources for the field
        # 2. Apply persona-specific filtering
        # 3. Calculate confidence based on data quality
        
        logger.debug(f"Extracting {field_name} from structured sources (priority: {source_priority})")
        
        # Placeholder: simulate extraction with high confidence for demographic data
        if source_priority == 'demographic':
            return FieldResult(
                field_name=field_name,
                data=f"extracted_{field_name}_from_structured",
                confidence=0.9,
                source="structured_persona_data",
                execution_time=0.1
            )
        
        return None
    
    async def _extract_from_unstructured_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext,
        extraction_type: str
    ) -> Optional[FieldResult]:
        """Extract field from unstructured documents."""
        logger.debug(f"Extracting {field_name} from unstructured sources (type: {extraction_type})")
        
        # Build extraction prompt for unstructured data
        prompt = f"""
        Extract the following persona information from the provided documents:
        
        Field: {field_name}
        Type: {extraction_type}
        Context: {context.instructions or 'General persona extraction'}
        
        Focus on {extraction_type} indicators and provide the most relevant value.
        If the information is not clearly available, return null.
        """
        
        try:
            extracted_value = await self.llm_provider.generate(prompt)
            
            # Calculate confidence based on extraction type and source quality
            confidence = self._calculate_extraction_confidence(extraction_type, field_name)
            
            return FieldResult(
                field_name=field_name,
                data=extracted_value,
                confidence=confidence,
                source=f"unstructured_{extraction_type}",
                execution_time=0.3
            )
            
        except Exception as e:
            logger.error(f"Unstructured extraction failed for {field_name}: {e}")
            return None
    
    async def _extract_from_chat_sources(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext,
        analysis_type: str
    ) -> Optional[FieldResult]:
        """Extract field from chat/conversation data."""
        logger.debug(f"Extracting {field_name} from chat sources (analysis: {analysis_type})")
        
        # Build chat analysis prompt
        prompt = f"""
        Analyze the following conversation data to extract persona information:
        
        Field: {field_name}
        Analysis Type: {analysis_type}
        
        Look for {analysis_type} patterns, preferences, and indicators.
        Provide the most relevant insight for this persona attribute.
        """
        
        try:
            analyzed_value = await self.llm_provider.generate(prompt)
            
            # Chat sources typically have medium confidence
            confidence = 0.7 if analysis_type == 'behavioral' else 0.6
            
            return FieldResult(
                field_name=field_name,
                data=analyzed_value,
                confidence=confidence,
                source=f"chat_{analysis_type}",
                execution_time=0.2
            )
            
        except Exception as e:
            logger.error(f"Chat analysis failed for {field_name}: {e}")
            return None
    
    def _build_derivation_prompt(
        self, 
        field_name: str, 
        field_spec: Any, 
        context: ExtractionContext
    ) -> str:
        """Build prompt for deriving complex persona attributes."""
        return f"""
        Derive the persona attribute '{field_name}' by analyzing all available data sources.
        
        Context: {context.instructions or 'Comprehensive persona analysis'}
        Target Sector: {context.sector}
        
        Consider:
        1. Demographic patterns and correlations
        2. Behavioral indicators and trends  
        3. Stated and implied preferences
        4. Cross-source consistency and conflicts
        
        Provide a well-reasoned derivation based on the available evidence.
        If insufficient data exists, indicate the confidence level and reasoning.
        """
    
    def _calculate_extraction_confidence(self, extraction_type: str, field_name: str) -> float:
        """Calculate confidence score based on extraction type and field characteristics."""
        base_confidence = {
            'demographic': 0.8,  # Usually factual and reliable
            'behavioral': 0.7,   # Observable but may require interpretation
            'preference': 0.6    # Subjective and context-dependent
        }
        
        confidence = base_confidence.get(extraction_type, 0.5)
        
        # Adjust based on field complexity
        if any(complex_term in field_name.lower() for complex_term in ['derived', 'calculated', 'inferred']):
            confidence *= 0.8
        
        return min(confidence, 1.0)
    
    def _calculate_derivation_confidence(self, field_name: str, context: ExtractionContext) -> float:
        """Calculate confidence for derived complex attributes."""
        # Base confidence for derivation is lower
        base_confidence = 0.6
        
        # Increase confidence based on source diversity
        source_count = len(self._get_available_sources(context))
        source_bonus = min(source_count * 0.1, 0.3)
        
        return min(base_confidence + source_bonus, 0.9)
    
    def _get_available_sources(self, context: ExtractionContext) -> List[str]:
        """Get list of available data sources for analysis."""
        # This would be populated from the actual data sources in context
        # For now, return a placeholder list
        return ['structured_data', 'documents', 'chat_logs']