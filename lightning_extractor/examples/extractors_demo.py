"""
Demo script showing the multi-scenario extraction engines in action.

This script demonstrates how to use the PersonaExtractor, KnowledgeGraphExtractor,
and FinancialExtractor for different extraction scenarios.
"""

import asyncio
import logging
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

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MockLLMProvider:
    """Mock LLM provider for demonstration purposes."""
    
    async def generate(self, prompt: str) -> str:
        """Mock generate method that returns realistic responses."""
        await asyncio.sleep(0.1)  # Simulate API call delay
        
        if "persona" in prompt.lower():
            if "age" in prompt.lower():
                return "32"
            elif "name" in prompt.lower():
                return "John Smith"
            elif "preference" in prompt.lower():
                return "Technology enthusiast, prefers online shopping, values convenience"
            else:
                return "Extracted persona data"
                
        elif "entity" in prompt.lower() or "knowledge" in prompt.lower():
            return '''[
                {
                    "name": "John Smith",
                    "type": "PERSON",
                    "properties": {"role": "Software Engineer", "department": "Engineering"},
                    "confidence": 0.9
                },
                {
                    "name": "TechCorp Inc",
                    "type": "ORGANIZATION", 
                    "properties": {"industry": "Technology", "size": "Large"},
                    "confidence": 0.8
                }
            ]'''
            
        elif "relationship" in prompt.lower():
            return '''[
                {
                    "source": "John Smith",
                    "target": "TechCorp Inc",
                    "type": "WORKS_FOR",
                    "properties": {"since": "2020", "position": "Senior Engineer"},
                    "confidence": 0.9
                }
            ]'''
            
        elif "financial" in prompt.lower() or "monetary" in prompt.lower():
            if "revenue" in prompt.lower():
                return '{"amount": 1250000.0, "currency": "USD", "confidence": 0.85}'
            elif "risk" in prompt.lower():
                return '{"score": 65, "scale": "0-100", "type": "credit", "classification": "medium"}'
            elif "ratio" in prompt.lower():
                return '{"value": 0.15, "formula": "net_income / revenue", "unit": "ratio", "confidence": 0.8}'
            else:
                return '{"amount": 100000.0, "currency": "USD", "confidence": 0.7}'
        
        return "Mock response"


async def demo_persona_extraction():
    """Demonstrate persona extraction capabilities."""
    print("\n" + "="*60)
    print("PERSONA EXTRACTION DEMO")
    print("="*60)
    
    # Create mock LLM provider
    llm_provider = MockLLMProvider()
    
    # Initialize persona extractor
    extractor = PersonaExtractor(llm_provider)
    
    # Create extraction context
    context = ExtractionContext(
        request_id="persona-demo-001",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.RETAIL,
        instructions="Extract comprehensive persona information for customer segmentation",
        output_schema={
            "age": {"type": "integer", "description": "Customer age"},
            "name": {"type": "string", "description": "Customer name"},
            "shopping_preferences": {"type": "string", "description": "Shopping behavior and preferences"},
            "income_level": {"type": "string", "description": "Estimated income bracket"},
            "lifestyle": {"type": "string", "description": "Lifestyle characteristics"}
        },
        performance_requirements=PerformanceRequirements()
    )
    
    print(f"Context: {context.instructions}")
    print(f"Target Sector: {context.sector}")
    print(f"Output Schema Fields: {list(context.output_schema.keys())}")
    print("\nExtracting persona data...")
    
    # Extract persona data
    results = []
    async for result in extractor.extract(context):
        results.append(result)
        print(f"  ✓ {result.field_name}: {result.data} (confidence: {result.confidence:.2f})")
    
    print(f"\nExtracted {len(results)} persona attributes successfully!")


async def demo_knowledge_graph_extraction():
    """Demonstrate knowledge graph extraction capabilities."""
    print("\n" + "="*60)
    print("KNOWLEDGE GRAPH EXTRACTION DEMO")
    print("="*60)
    
    # Create mock LLM provider
    llm_provider = MockLLMProvider()
    
    # Initialize knowledge graph extractor
    extractor = KnowledgeGraphExtractor(llm_provider)
    
    # Create extraction context
    context = ExtractionContext(
        request_id="kg-demo-001",
        intent=ExtractionIntent.KNOWLEDGE_GRAPH,
        sector=TargetSector.TECHNOLOGY,
        instructions="Extract entities and relationships for organizational knowledge graph",
        output_schema={
            "entities": {"type": "array", "description": "Identified entities with types and properties"},
            "relationships": {"type": "array", "description": "Relationships between entities"},
            "hierarchies": {"type": "array", "description": "Hierarchical structures"},
            "clusters": {"type": "array", "description": "Entity clusters and associations"}
        },
        performance_requirements=PerformanceRequirements()
    )
    
    print(f"Context: {context.instructions}")
    print(f"Target Sector: {context.sector}")
    print(f"Output Schema Fields: {list(context.output_schema.keys())}")
    print("\nExtracting knowledge graph components...")
    
    # Extract knowledge graph data
    results = []
    async for result in extractor.extract(context):
        results.append(result)
        if isinstance(result.data, list) and result.data:
            print(f"  ✓ {result.field_name}: {len(result.data)} items (confidence: {result.confidence:.2f})")
            if result.field_name == "entities" and result.data:
                for entity in result.data[:2]:  # Show first 2 entities
                    print(f"    - {entity.get('name', 'Unknown')} ({entity.get('type', 'Unknown')})")
        else:
            print(f"  ✓ {result.field_name}: {result.data} (confidence: {result.confidence:.2f})")
    
    print(f"\nExtracted {len(results)} knowledge graph components successfully!")


async def demo_financial_extraction():
    """Demonstrate financial analysis extraction capabilities."""
    print("\n" + "="*60)
    print("FINANCIAL ANALYSIS EXTRACTION DEMO")
    print("="*60)
    
    # Create mock LLM provider
    llm_provider = MockLLMProvider()
    
    # Initialize financial extractor
    extractor = FinancialExtractor(llm_provider)
    
    # Create extraction context
    context = ExtractionContext(
        request_id="financial-demo-001",
        intent=ExtractionIntent.FINANCIAL_ANALYSIS,
        sector=TargetSector.FINANCE,
        instructions="Extract financial metrics and risk indicators for investment analysis",
        output_schema={
            "annual_revenue": {"type": "number", "description": "Annual revenue in USD"},
            "profit_margin": {"type": "number", "description": "Net profit margin ratio"},
            "credit_risk_score": {"type": "number", "description": "Credit risk assessment score"},
            "transaction_volume": {"type": "number", "description": "Monthly transaction volume"},
            "debt_to_equity_ratio": {"type": "number", "description": "Debt to equity financial ratio"}
        },
        performance_requirements=PerformanceRequirements()
    )
    
    print(f"Context: {context.instructions}")
    print(f"Target Sector: {context.sector}")
    print(f"Output Schema Fields: {list(context.output_schema.keys())}")
    print("\nExtracting financial data...")
    
    # Extract financial data
    results = []
    async for result in extractor.extract(context):
        results.append(result)
        if isinstance(result.data, dict):
            # Handle complex financial data structures
            if 'amount' in result.data:
                amount = result.data['amount']
                currency = result.data.get('currency', 'USD')
                print(f"  ✓ {result.field_name}: {currency} {amount:,.2f} (confidence: {result.confidence:.2f})")
            elif 'value' in result.data:
                value = result.data['value']
                unit = result.data.get('unit', '')
                print(f"  ✓ {result.field_name}: {value} {unit} (confidence: {result.confidence:.2f})")
            else:
                print(f"  ✓ {result.field_name}: {result.data} (confidence: {result.confidence:.2f})")
        else:
            print(f"  ✓ {result.field_name}: {result.data} (confidence: {result.confidence:.2f})")
    
    print(f"\nExtracted {len(results)} financial metrics successfully!")


async def demo_extractor_selection():
    """Demonstrate automatic extractor selection based on intent."""
    print("\n" + "="*60)
    print("EXTRACTOR SELECTION DEMO")
    print("="*60)
    
    llm_provider = MockLLMProvider()
    
    # Create all extractors
    extractors = {
        'persona': PersonaExtractor(llm_provider),
        'knowledge_graph': KnowledgeGraphExtractor(llm_provider),
        'financial': FinancialExtractor(llm_provider)
    }
    
    # Test different intents
    test_intents = [
        ("persona", ExtractionIntent.PERSONA),
        ("knowledge_graph", ExtractionIntent.KNOWLEDGE_GRAPH),
        ("financial_analysis", ExtractionIntent.FINANCIAL_ANALYSIS),
        ("invalid_intent", "invalid_intent")
    ]
    
    print("Testing extractor intent support:")
    for intent_name, intent_value in test_intents:
        print(f"\nIntent: {intent_name}")
        for name, extractor in extractors.items():
            supports = extractor.supports_intent(intent_value)
            status = "✓ SUPPORTS" if supports else "✗ Does not support"
            print(f"  {name.replace('_', ' ').title()} Extractor: {status}")


async def main():
    """Run all extraction demos."""
    print("Lightning Data Extractor - Multi-Scenario Extraction Engines Demo")
    print("=" * 80)
    
    try:
        # Run individual extraction demos
        await demo_persona_extraction()
        await demo_knowledge_graph_extraction()
        await demo_financial_extraction()
        
        # Demonstrate extractor selection
        await demo_extractor_selection()
        
        print("\n" + "="*60)
        print("DEMO COMPLETED SUCCESSFULLY!")
        print("="*60)
        print("\nKey Features Demonstrated:")
        print("• Persona extraction for customer segmentation")
        print("• Knowledge graph construction with entities and relationships")
        print("• Financial analysis with monetary values and risk indicators")
        print("• Automatic extractor selection based on extraction intent")
        print("• Confidence scoring and error handling")
        print("• SOLID architecture with BaseExtractor interface")
        
    except Exception as e:
        logger.error(f"Demo failed: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())