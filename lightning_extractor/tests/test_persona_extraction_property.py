"""
Property-based tests for persona extraction focus.

**Feature: lightning-data-extractor, Property 29: Persona extraction focus**

Tests that persona extraction requests prioritize demographic, behavioral, 
and preference data as specified in Requirements 7.1.
"""

import pytest
import asyncio
from hypothesis import given, strategies as st, settings
from unittest.mock import AsyncMock
from typing import Dict, Any, List

from lightning_extractor.core.models import (
    ExtractionContext,
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements,
    FieldResult
)
from lightning_extractor.extractors.persona_extractor import PersonaExtractor


class MockLLMProvider:
    """Mock LLM provider for property testing."""
    
    async def generate(self, prompt: str) -> str:
        """Mock generate method that returns predictable responses."""
        if "demographic" in prompt.lower():
            return "demographic_data_extracted"
        elif "behavioral" in prompt.lower():
            return "behavioral_data_extracted"
        elif "preference" in prompt.lower():
            return "preference_data_extracted"
        else:
            return "generic_extracted_data"


# Strategy for generating demographic field names (using exact matches from PersonaExtractor.DEMOGRAPHIC_FIELDS)
demographic_fields = st.sampled_from([
    'age', 'gender', 'location', 'occupation', 'education', 'income',
    'marital_status', 'family_size', 'ethnicity', 'language'
])

# Strategy for generating behavioral field names (using exact matches from PersonaExtractor.BEHAVIORAL_FIELDS)
behavioral_fields = st.sampled_from([
    'purchase_behavior', 'online_activity', 'communication_preferences', 
    'decision_making_style', 'lifestyle', 'hobbies', 'interests', 
    'brand_loyalty', 'shopping_frequency'
])

# Strategy for generating preference field names (using exact matches from PersonaExtractor.PREFERENCE_FIELDS)
preference_fields = st.sampled_from([
    'product_preferences', 'brand_preferences', 'channel_preferences',
    'content_preferences', 'communication_style', 'values', 'motivations',
    'pain_points', 'goals', 'priorities'
])

# Strategy for generating non-persona field names
non_persona_fields = st.sampled_from([
    'transaction_id', 'order_date', 'product_sku', 'system_timestamp',
    'database_id', 'api_key', 'session_token', 'log_level',
    'server_response', 'error_code', 'batch_number', 'file_path'
])

# Strategy for generating mixed output schemas
@st.composite
def output_schema_strategy(draw):
    """Generate output schemas with different combinations of field types."""
    schema = {}
    
    # Always include at least one persona-related field
    persona_field_type = draw(st.sampled_from(['demographic', 'behavioral', 'preference']))
    
    if persona_field_type == 'demographic':
        field_name = draw(demographic_fields)
    elif persona_field_type == 'behavioral':
        field_name = draw(behavioral_fields)
    else:
        field_name = draw(preference_fields)
    
    schema[field_name] = {"type": "string"}
    
    # Optionally add more persona fields
    num_additional_persona = draw(st.integers(min_value=0, max_value=3))
    for _ in range(num_additional_persona):
        field_type = draw(st.sampled_from(['demographic', 'behavioral', 'preference']))
        if field_type == 'demographic':
            field_name = draw(demographic_fields)
        elif field_type == 'behavioral':
            field_name = draw(behavioral_fields)
        else:
            field_name = draw(preference_fields)
        
        if field_name not in schema:
            schema[field_name] = {"type": draw(st.sampled_from(["string", "integer", "object"]))}
    
    # Optionally add non-persona fields
    num_non_persona = draw(st.integers(min_value=0, max_value=2))
    for _ in range(num_non_persona):
        field_name = draw(non_persona_fields)
        if field_name not in schema:
            schema[field_name] = {"type": "string"}
    
    return schema


@st.composite
def extraction_context_strategy(draw):
    """Generate extraction contexts for persona extraction."""
    output_schema = draw(output_schema_strategy())
    
    return ExtractionContext(
        request_id=f"test-{draw(st.integers(min_value=1, max_value=9999))}",
        intent=ExtractionIntent.PERSONA,
        sector=draw(st.sampled_from(list(TargetSector))),
        instructions=draw(st.one_of(st.none(), st.text(min_size=1, max_size=100))),
        output_schema=output_schema,
        performance_requirements=PerformanceRequirements()
    )


class TestPersonaExtractionFocus:
    """Property-based tests for persona extraction focus."""
    
    @pytest.mark.property
    def test_persona_extraction_prioritizes_persona_data(self):
        """
        **Feature: lightning-data-extractor, Property 29: Persona extraction focus**
        **Validates: Requirements 7.1**
        
        Property: For any persona extraction request, the system should prioritize 
        demographic, behavioral, and preference data.
        """
        @given(context=extraction_context_strategy())
        @settings(max_examples=50, deadline=None)
        def property_test(context: ExtractionContext):
            async def run_async_test():
                # Arrange
                extractor = PersonaExtractor(MockLLMProvider())
                
                # Act - Extract data and collect results
                results = []
                async for result in extractor.extract(context):
                    results.append(result)
                
                # Assert - Verify persona focus
                assert len(results) > 0, "Persona extraction should produce results"
                
                # Categorize the output schema fields
                field_categories = extractor._categorize_output_fields(context.output_schema)
                
                # Verify that persona-related fields are properly categorized
                all_persona_fields = (
                    field_categories['demographic'] + 
                    field_categories['behavioral'] + 
                    field_categories['preference']
                )
                
                # At least one field should be categorized as persona-related
                assert len(all_persona_fields) > 0, (
                    "Persona extraction should identify at least one demographic, "
                    "behavioral, or preference field"
                )
                
                # Verify that results exist for persona-related fields
                result_field_names = {result.field_name for result in results}
                persona_results = [
                    field_name for field_name in all_persona_fields 
                    if field_name in result_field_names
                ]
                
                assert len(persona_results) > 0, (
                    "Persona extraction should produce results for persona-related fields"
                )
                
                # Verify that persona-related results have appropriate sources
                # Sources should indicate persona extraction (containing persona, demographic, behavioral, preference, etc.)
                persona_source_indicators = ['persona', 'demographic', 'behavioral', 'preference', 'structured', 'chat', 'unstructured']
                for result in results:
                    if result.field_name in all_persona_fields:
                        has_persona_source = any(indicator in result.source.lower() for indicator in persona_source_indicators)
                        assert has_persona_source, (
                            f"Persona field {result.field_name} should have persona-related source "
                            f"(containing one of {persona_source_indicators}), got: {result.source}"
                        )
            
            # Run the async test
            asyncio.run(run_async_test())
        
        # Execute the property test
        property_test()
    
    @pytest.mark.property
    def test_field_categorization_accuracy(self):
        """
        **Feature: lightning-data-extractor, Property 29: Persona extraction focus**
        **Validates: Requirements 7.1**
        
        Property: For any combination of demographic, behavioral, and preference field names,
        the persona extractor should correctly categorize them into their respective types.
        """
        @given(
            demographic_field=demographic_fields,
            behavioral_field=behavioral_fields,
            preference_field=preference_fields
        )
        @settings(max_examples=30, deadline=None)
        def property_test(demographic_field: str, behavioral_field: str, preference_field: str):
            # Arrange
            extractor = PersonaExtractor(MockLLMProvider())
            
            output_schema = {
                demographic_field: {"type": "string"},
                behavioral_field: {"type": "string"},
                preference_field: {"type": "string"}
            }
            
            # Act
            categories = extractor._categorize_output_fields(output_schema)
            
            # Assert
            assert demographic_field in categories['demographic'], (
                f"Field '{demographic_field}' should be categorized as demographic"
            )
            assert behavioral_field in categories['behavioral'], (
                f"Field '{behavioral_field}' should be categorized as behavioral"
            )
            assert preference_field in categories['preference'], (
                f"Field '{preference_field}' should be categorized as preference"
            )
        
        # Execute the property test
        property_test()
    
    @pytest.mark.property
    def test_non_persona_fields_categorized_as_complex(self):
        """
        **Feature: lightning-data-extractor, Property 29: Persona extraction focus**
        **Validates: Requirements 7.1**
        
        Property: For any non-persona field, the extractor should categorize it as 
        complex (requiring cross-source derivation) rather than as a primary persona type.
        """
        @given(non_persona_field=non_persona_fields)
        @settings(max_examples=20, deadline=None)
        def property_test(non_persona_field: str):
            # Arrange
            extractor = PersonaExtractor(MockLLMProvider())
            
            output_schema = {
                non_persona_field: {"type": "string"}
            }
            
            # Act
            categories = extractor._categorize_output_fields(output_schema)
            
            # Assert
            assert non_persona_field in categories['complex'], (
                f"Non-persona field '{non_persona_field}' should be categorized as complex"
            )
            assert non_persona_field not in categories['demographic'], (
                f"Non-persona field '{non_persona_field}' should not be categorized as demographic"
            )
            assert non_persona_field not in categories['behavioral'], (
                f"Non-persona field '{non_persona_field}' should not be categorized as behavioral"
            )
            assert non_persona_field not in categories['preference'], (
                f"Non-persona field '{non_persona_field}' should not be categorized as preference"
            )
        
        # Execute the property test
        property_test()
    
    @pytest.mark.property
    def test_persona_extraction_confidence_scoring(self):
        """
        **Feature: lightning-data-extractor, Property 29: Persona extraction focus**
        **Validates: Requirements 7.1**
        
        Property: For any persona extraction request, confidence scores should reflect
        the reliability of different persona data types (demographic > behavioral > preference).
        """
        @given(context=extraction_context_strategy())
        @settings(max_examples=30, deadline=None)
        def property_test(context: ExtractionContext):
            async def run_async_test():
                # Arrange
                extractor = PersonaExtractor(MockLLMProvider())
                
                # Act
                results = []
                async for result in extractor.extract(context):
                    results.append(result)
                
                # Assert
                field_categories = extractor._categorize_output_fields(context.output_schema)
                
                # Verify confidence scores are within valid range
                for result in results:
                    assert 0.0 <= result.confidence <= 1.0, (
                        f"Confidence score {result.confidence} for field {result.field_name} "
                        f"should be between 0.0 and 1.0"
                    )
                
                # Check confidence patterns for different field types
                demographic_confidences = []
                behavioral_confidences = []
                preference_confidences = []
                
                for result in results:
                    if result.field_name in field_categories['demographic'] and result.confidence > 0:
                        demographic_confidences.append(result.confidence)
                    elif result.field_name in field_categories['behavioral'] and result.confidence > 0:
                        behavioral_confidences.append(result.confidence)
                    elif result.field_name in field_categories['preference'] and result.confidence > 0:
                        preference_confidences.append(result.confidence)
                
                # If we have results from multiple categories, verify relative confidence patterns
                if demographic_confidences and behavioral_confidences:
                    avg_demographic = sum(demographic_confidences) / len(demographic_confidences)
                    avg_behavioral = sum(behavioral_confidences) / len(behavioral_confidences)
                    
                    # Demographic data should generally have higher confidence than behavioral
                    # (allowing some tolerance for variation)
                    assert avg_demographic >= avg_behavioral - 0.2, (
                        f"Demographic confidence ({avg_demographic:.2f}) should be at least "
                        f"as high as behavioral confidence ({avg_behavioral:.2f})"
                    )
                
                if behavioral_confidences and preference_confidences:
                    avg_behavioral = sum(behavioral_confidences) / len(behavioral_confidences)
                    avg_preference = sum(preference_confidences) / len(preference_confidences)
                    
                    # Behavioral data should generally have higher confidence than preference
                    assert avg_behavioral >= avg_preference - 0.2, (
                        f"Behavioral confidence ({avg_behavioral:.2f}) should be at least "
                        f"as high as preference confidence ({avg_preference:.2f})"
                    )
            
            # Run the async test
            asyncio.run(run_async_test())
        
        # Execute the property test
        property_test()


# Simple integration test to verify the property tests work
def test_persona_extraction_integration():
    """Integration test to verify persona extraction works correctly."""
    import asyncio
    
    async def run_test():
        # Test with a simple demographic field
        context = ExtractionContext(
            request_id="test-123",
            intent=ExtractionIntent.PERSONA,
            sector=TargetSector.GENERAL,
            output_schema={"age": {"type": "integer"}, "preferences": {"type": "object"}},
            performance_requirements=PerformanceRequirements()
        )
        
        extractor = PersonaExtractor(MockLLMProvider())
        
        # Test extraction
        results = []
        async for result in extractor.extract(context):
            results.append(result)
        
        assert len(results) > 0, "Should produce results"
        
        # Test categorization
        categories = extractor._categorize_output_fields(context.output_schema)
        assert "age" in categories['demographic'], "Age should be demographic"
        # "preferences" is a general term that gets categorized as complex (requiring cross-source derivation)
        assert "preferences" in categories['complex'], "Preferences should be in complex category"
    
    asyncio.run(run_test())


if __name__ == "__main__":
    test_persona_extraction_integration()