"""
Demo script for Output Synthesis & QA Agent.

This script demonstrates:
1. Merging outputs from structured and unstructured pipelines
2. Validating completeness against required schema
3. Computing confidence scores
4. Detecting and handling PII
5. Generating feedback for incomplete data
"""

import asyncio
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.multi_agent_extractor.agents.output_synthesis_qa_agent import (
    OutputSynthesisQAAgent,
    ValidatorTool,
    PIIDetectorTool,
)
from src.multi_agent_extractor.llm.factory import LLMProviderFactory
from src.multi_agent_extractor.config.settings import get_config


async def demo_basic_synthesis():
    """Demonstrate basic output synthesis."""
    print("\n" + "="*80)
    print("DEMO 1: Basic Output Synthesis")
    print("="*80)
    
    # Initialize agent
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # Simulate outputs from different pipelines
    structured_output = {
        "name": "John Doe",
        "age": 35,
        "occupation": "Software Engineer"
    }
    
    unstructured_output = {
        "name": "John Doe",
        "email": "john.doe@example.com",
        "skills": ["Python", "Machine Learning", "Data Science"]
    }
    
    desired_schema = {
        "name": "string",
        "age": "integer",
        "occupation": "string",
        "email": "string"
    }
    
    optional_schema = {
        "skills": "list"
    }
    
    print("\nStructured Output:")
    print(structured_output)
    print("\nUnstructured Output:")
    print(unstructured_output)
    
    # Execute synthesis
    result = await agent.execute(
        request_id="demo-1",
        structured_output=structured_output,
        unstructured_output=unstructured_output,
        desired_schema=desired_schema,
        optional_schema=optional_schema
    )
    
    print("\n" + "-"*80)
    print("Synthesized Output:")
    print(result.data)
    print("\nConfidence Scores:")
    for field, score in result.confidence.items():
        print(f"  {field}: {score:.2f}")
    print("\nValidation:")
    print(f"  Complete: {result.validation.is_complete}")
    print(f"  Missing Required: {result.validation.missing_required_fields}")
    print(f"  Populated Optional: {result.validation.populated_optional_fields}")
    print("\nSources:")
    for field, sources in result.sources.items():
        print(f"  {field}: {', '.join(sources)}")


async def demo_conflict_resolution():
    """Demonstrate conflict resolution when sources disagree."""
    print("\n" + "="*80)
    print("DEMO 2: Conflict Resolution")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # Conflicting data from different sources
    structured_output = {
        "company": "TechCorp Inc.",
        "revenue": 5000000
    }
    
    unstructured_output = {
        "company": "TechCorp",  # Slightly different
        "revenue": 4800000,  # Different value
        "founded": 2015
    }
    
    previous_output = {
        "company": "TechCorp Inc.",
        "employees": 50
    }
    
    desired_schema = {
        "company": "string",
        "revenue": "number",
        "founded": "integer"
    }
    
    print("\nStructured Output:", structured_output)
    print("Unstructured Output:", unstructured_output)
    print("Previous Output:", previous_output)
    
    result = await agent.execute(
        request_id="demo-2",
        structured_output=structured_output,
        unstructured_output=unstructured_output,
        previous_output=previous_output,
        desired_schema=desired_schema
    )
    
    print("\n" + "-"*80)
    print("Merged Output (Structured data takes priority):")
    print(result.data)
    print("\nConfidence Scores:")
    for field, score in result.confidence.items():
        print(f"  {field}: {score:.2f}")


async def demo_pii_detection():
    """Demonstrate PII detection and handling."""
    print("\n" + "="*80)
    print("DEMO 3: PII Detection and Handling")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    
    # Test with redaction disabled (just flagging)
    agent_flag = OutputSynthesisQAAgent(llm_provider=llm_provider, redact_pii=False)
    
    # Test with redaction enabled
    agent_redact = OutputSynthesisQAAgent(llm_provider=llm_provider, redact_pii=True)
    
    structured_output = {
        "name": "Jane Smith",
        "contact": "jane.smith@example.com or call 555-123-4567",
        "ssn": "123-45-6789",
        "notes": "Credit card on file: 4532-1234-5678-9010"
    }
    
    desired_schema = {
        "name": "string",
        "contact": "string",
        "ssn": "string",
        "notes": "string"
    }
    
    print("\nOriginal Data:")
    print(structured_output)
    
    # Test flagging only
    print("\n" + "-"*80)
    print("With PII Flagging (redact_pii=False):")
    result_flag = await agent_flag.execute(
        request_id="demo-3a",
        structured_output=structured_output,
        desired_schema=desired_schema
    )
    print(result_flag.data)
    
    # Test redaction
    print("\n" + "-"*80)
    print("With PII Redaction (redact_pii=True):")
    result_redact = await agent_redact.execute(
        request_id="demo-3b",
        structured_output=structured_output,
        desired_schema=desired_schema
    )
    print(result_redact.data)


async def demo_validation_and_feedback():
    """Demonstrate validation and feedback loop."""
    print("\n" + "="*80)
    print("DEMO 4: Validation and Feedback Loop")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # Incomplete data
    structured_output = {
        "name": "Alice Johnson",
        "email": "alice@example.com"
    }
    
    desired_schema = {
        "name": "string",
        "email": "string",
        "phone": "string",  # Missing
        "address": "string",  # Missing
        "occupation": "string"  # Missing
    }
    
    optional_schema = {
        "linkedin": "string",
        "github": "string"
    }
    
    print("\nIncomplete Data:")
    print(structured_output)
    print("\nRequired Schema:")
    print(list(desired_schema.keys()))
    
    result = await agent.execute(
        request_id="demo-4",
        structured_output=structured_output,
        desired_schema=desired_schema,
        optional_schema=optional_schema,
        feedback_iteration=0
    )
    
    print("\n" + "-"*80)
    print("Validation Results:")
    print(f"  Complete: {result.validation.is_complete}")
    print(f"  Missing Required Fields: {result.validation.missing_required_fields}")
    print(f"  Quality Issues: {result.validation.quality_issues}")
    
    print(f"\nRequires Feedback: {result.requires_feedback}")
    
    if result.feedback:
        print("\nFeedback for Re-extraction:")
        print(f"  Iteration: {result.feedback['iteration']}")
        print(f"  Missing Fields: {result.feedback['missing_fields']}")
        print("\n  Refinement Hints:")
        for field, hints in result.feedback['refinement_hints'].items():
            print(f"    {field}:")
            for hint in hints:
                print(f"      - {hint}")


async def demo_quality_checks():
    """Demonstrate quality checking."""
    print("\n" + "="*80)
    print("DEMO 5: Quality Checks")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # Data with quality issues
    structured_output = {
        "name": "Bob",  # Very short
        "status": "N/A",  # Placeholder
        "description": "TBD",  # Placeholder
        "value": "unknown"  # Placeholder
    }
    
    desired_schema = {
        "name": "string",
        "status": "string",
        "description": "string",
        "value": "string"
    }
    
    print("\nData with Quality Issues:")
    print(structured_output)
    
    result = await agent.execute(
        request_id="demo-5",
        structured_output=structured_output,
        desired_schema=desired_schema
    )
    
    print("\n" + "-"*80)
    print("Quality Issues Detected:")
    for issue in result.validation.quality_issues:
        print(f"  - {issue}")
    
    print("\nConfidence Scores (lower due to quality issues):")
    for field, score in result.confidence.items():
        print(f"  {field}: {score:.2f}")


async def demo_stateful_processing():
    """Demonstrate stateful processing with previous output."""
    print("\n" + "="*80)
    print("DEMO 6: Stateful Processing")
    print("="*80)
    
    config = get_config()
    llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
    agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
    
    # First extraction
    print("\nFirst Extraction:")
    previous_output = {
        "name": "Charlie Brown",
        "age": 28,
        "skills": ["Python", "SQL"]
    }
    print(previous_output)
    
    # Second extraction with new data
    print("\nSecond Extraction (new data):")
    structured_output = {
        "age": 29,  # Updated
        "occupation": "Data Analyst"  # New field
    }
    
    unstructured_output = {
        "skills": ["Python", "SQL", "Tableau"],  # Extended list
        "certifications": ["AWS Certified"]  # New field
    }
    print("Structured:", structured_output)
    print("Unstructured:", unstructured_output)
    
    desired_schema = {
        "name": "string",
        "age": "integer",
        "occupation": "string",
        "skills": "list"
    }
    
    result = await agent.execute(
        request_id="demo-6",
        structured_output=structured_output,
        unstructured_output=unstructured_output,
        previous_output=previous_output,
        desired_schema=desired_schema
    )
    
    print("\n" + "-"*80)
    print("Merged Output (combines all sources):")
    print(result.data)
    print("\nSources:")
    for field, sources in result.sources.items():
        print(f"  {field}: {', '.join(sources)}")


async def main():
    """Run all demos."""
    print("\n" + "="*80)
    print("OUTPUT SYNTHESIS & QA AGENT DEMO")
    print("="*80)
    
    try:
        await demo_basic_synthesis()
        await demo_conflict_resolution()
        await demo_pii_detection()
        await demo_validation_and_feedback()
        await demo_quality_checks()
        await demo_stateful_processing()
        
        print("\n" + "="*80)
        print("All demos completed successfully!")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\nError running demos: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
