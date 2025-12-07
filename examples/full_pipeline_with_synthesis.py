"""
Full pipeline integration example with Output Synthesis & QA Agent.

This example demonstrates how the Output Synthesis & QA Agent integrates
with the complete multi-agent pipeline.
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.multi_agent_extractor.agents import (
    OutputSynthesisQAAgent,
)
from src.multi_agent_extractor.llm.factory import LLMProviderFactory
from src.multi_agent_extractor.config.settings import get_config


async def simulate_full_pipeline():
    """
    Simulate a full pipeline execution with synthesis.
    
    This shows how the orchestrator would coordinate:
    1. Structured data pipeline
    2. Unstructured data pipeline
    3. Output synthesis & QA
    4. Feedback loop (if needed)
    """
    print("\n" + "="*80)
    print("FULL PIPELINE SIMULATION WITH OUTPUT SYNTHESIS")
    print("="*80)
    
    # Initialize
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    synthesis_agent = OutputSynthesisQAAgent(
        llm_provider=llm_provider,
        redact_pii=True,
        max_feedback_iterations=3
    )
    
    # Simulate user request
    request = {
        "request_id": "pipeline-demo-1",
        "user_intent": "Extract comprehensive employee profile information",
        "desired_output_schema": {
            "name": "string",
            "email": "string",
            "phone": "string",
            "department": "string",
            "position": "string",
            "skills": "list",
            "certifications": "list"
        },
        "optional_output_schema": {
            "linkedin": "string",
            "github": "string",
            "years_experience": "integer"
        }
    }
    
    print("\nUser Request:")
    print(f"  Intent: {request['user_intent']}")
    print(f"  Required Fields: {list(request['desired_output_schema'].keys())}")
    print(f"  Optional Fields: {list(request['optional_output_schema'].keys())}")
    
    # Stage 1: Structured Data Pipeline
    print("\n" + "-"*80)
    print("STAGE 1: Structured Data Pipeline")
    print("-"*80)
    
    # Simulate structured data extraction from CSV/JSON
    structured_output = {
        "name": "Sarah Johnson",
        "email": "sarah.johnson@company.com",
        "department": "Engineering",
        "position": "Senior Software Engineer",
        "years_experience": 8
    }
    
    print("Structured data extracted:")
    for key, value in structured_output.items():
        print(f"  {key}: {value}")
    
    # Stage 2: Unstructured Data Pipeline
    print("\n" + "-"*80)
    print("STAGE 2: Unstructured Data Pipeline")
    print("-"*80)
    
    # Simulate unstructured data extraction from PDF/DOCX
    unstructured_output = {
        "name": "Sarah Johnson",
        "phone": "555-987-6543",
        "skills": ["Python", "Java", "Kubernetes", "AWS"],
        "certifications": ["AWS Solutions Architect", "Kubernetes Administrator"],
        "linkedin": "linkedin.com/in/sarahjohnson"
    }
    
    print("Unstructured data extracted:")
    for key, value in unstructured_output.items():
        print(f"  {key}: {value}")
    
    # Stage 3: Output Synthesis & QA
    print("\n" + "-"*80)
    print("STAGE 3: Output Synthesis & Quality Assurance")
    print("-"*80)
    
    result = await synthesis_agent.execute(
        request_id=request["request_id"],
        structured_output=structured_output,
        unstructured_output=unstructured_output,
        desired_schema=request["desired_output_schema"],
        optional_schema=request["optional_output_schema"],
        feedback_iteration=0
    )
    
    print("\nSynthesized Output:")
    for key, value in result.data.items():
        print(f"  {key}: {value}")
    
    print("\nValidation Results:")
    print(f"  Complete: {result.validation.is_complete}")
    print(f"  Missing Required: {result.validation.missing_required_fields}")
    print(f"  Populated Optional: {result.validation.populated_optional_fields}")
    
    print("\nConfidence Scores:")
    for field, score in sorted(result.confidence.items()):
        print(f"  {field}: {score:.2f}")
    
    print("\nData Sources:")
    for field, sources in sorted(result.sources.items()):
        print(f"  {field}: {', '.join(sources)}")
    
    # Stage 4: Feedback Loop (if needed)
    if result.requires_feedback:
        print("\n" + "-"*80)
        print("STAGE 4: Feedback Loop Triggered")
        print("-"*80)
        
        print(f"\nMissing fields: {result.feedback['missing_fields']}")
        print("\nRefinement hints:")
        for field, hints in result.feedback['refinement_hints'].items():
            print(f"\n  {field}:")
            for hint in hints[:3]:  # Show first 3 hints
                print(f"    - {hint}")
        
        print("\nSuggested strategies:")
        for field, strategies in result.feedback['search_strategies'].items():
            print(f"  {field}: {', '.join(strategies)}")
        
        print("\n→ Orchestrator would re-trigger extraction agents with refined criteria")
    else:
        print("\n" + "-"*80)
        print("✓ Pipeline Complete - No Feedback Needed")
        print("-"*80)
    
    # Final Response
    print("\n" + "="*80)
    print("FINAL RESPONSE TO USER")
    print("="*80)
    
    response = {
        "request_id": request["request_id"],
        "status": "success" if result.validation.is_complete else "partial",
        "output_data": result.data,
        "metadata": {
            "confidence_scores": result.confidence,
            "sources": result.sources,
            "validation": {
                "complete": result.validation.is_complete,
                "missing_fields": result.validation.missing_required_fields,
                "quality_issues": result.validation.quality_issues
            }
        }
    }
    
    print(f"\nStatus: {response['status'].upper()}")
    print(f"Fields Extracted: {len(response['output_data'])}")
    print(f"Average Confidence: {sum(result.confidence.values()) / len(result.confidence):.2f}")
    
    if result.validation.quality_issues:
        print(f"\nQuality Issues: {len(result.validation.quality_issues)}")
        for issue in result.validation.quality_issues[:3]:
            print(f"  - {issue}")


async def simulate_stateful_pipeline():
    """
    Simulate a stateful pipeline with previous output.
    
    This demonstrates how the system builds on previous extractions.
    """
    print("\n" + "="*80)
    print("STATEFUL PIPELINE SIMULATION")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    synthesis_agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # First extraction (initial profile)
    print("\nFirst Extraction (Initial Profile):")
    print("-"*80)
    
    structured_output_1 = {
        "name": "Michael Chen",
        "email": "michael.chen@company.com",
        "department": "Data Science"
    }
    
    result_1 = await synthesis_agent.execute(
        request_id="stateful-1",
        structured_output=structured_output_1,
        desired_schema={
            "name": "string",
            "email": "string",
            "department": "string",
            "position": "string",
            "skills": "list"
        }
    )
    
    print("Initial output:")
    print(result_1.data)
    print(f"Complete: {result_1.validation.is_complete}")
    
    # Second extraction (enrichment)
    print("\n\nSecond Extraction (Enrichment with Previous Data):")
    print("-"*80)
    
    unstructured_output_2 = {
        "position": "Lead Data Scientist",
        "skills": ["Python", "TensorFlow", "SQL"]
    }
    
    result_2 = await synthesis_agent.execute(
        request_id="stateful-2",
        unstructured_output=unstructured_output_2,
        previous_output=result_1.data,  # Include previous extraction
        desired_schema={
            "name": "string",
            "email": "string",
            "department": "string",
            "position": "string",
            "skills": "list"
        }
    )
    
    print("Enriched output:")
    print(result_2.data)
    print(f"Complete: {result_2.validation.is_complete}")
    
    print("\nData evolution:")
    print(f"  Fields added: position, skills")
    print(f"  Fields preserved: name, email, department")
    print(f"  Sources: {set(s for sources in result_2.sources.values() for s in sources)}")


async def main():
    """Run all integration examples."""
    try:
        await simulate_full_pipeline()
        await simulate_stateful_pipeline()
        
        print("\n" + "="*80)
        print("✓ All integration examples completed successfully!")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
