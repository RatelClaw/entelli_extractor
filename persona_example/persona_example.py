#!/usr/bin/env python3
"""
Persona Extraction Example

This example demonstrates extracting comprehensive user personas from:
- Structured data (CSV): Demographics, income, occupation
- Unstructured data (PDF): Context, interests, behavioral insights

Uses Groq LLM provider (configured in .env) for fast, reliable extraction
without rate limiting issues.

Directory Structure:
    persona_example/
    ├── structured_data/
    │   └── test.csv          # User demographic data
    ├── unstructured_data/
    │   └── person_pdf.pdf    # User profile document
    └── persona_example.py    # This file

Usage:
    python persona_example/persona_example.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.multi_agent_extractor.orchestrator import MultiAgentOrchestrator
from src.multi_agent_extractor.models.schemas import RequestSchema
from src.multi_agent_extractor.config.settings import get_config


async def extract_persona():
    """Extract user persona from structured and unstructured data."""
    
    print("\n" + "="*80)
    print("PERSONA EXTRACTION EXAMPLE")
    print("="*80)
    
    # Get current directory
    example_dir = Path(__file__).parent
    
    # # Define input files
    csv_file = str(example_dir / "structured_data" / "test.csv")
    pdf_file = str(example_dir / "unstructured_data" / "person_pdf.pdf")
    # Define input files
    # csv_file = str(example_dir / "structured_data" / "p1.csv")
    # pdf_file = str(example_dir / "unstructured_data" / "p1.pdf")
    
    # Verify files exist
    if not Path(csv_file).exists():
        print(f"\n❌ ERROR: {csv_file} not found")
        print("Please ensure test.csv is in the structured_data folder")
        return
    
    if not Path(pdf_file).exists():
        print(f"\n❌ ERROR: {pdf_file} not found")
        print("Please ensure person_pdf.pdf is in the unstructured_data folder")
        return
    
    print(f"\n✓ Input files located:")
    print(f"  Structured: {Path(csv_file).name}")
    print(f"  Unstructured: {Path(pdf_file).name}")
    
    # Initialize orchestrator
    print("\n" + "-"*80)
    print("Initializing Multi-Agent System")
    print("-"*80)
    
    config = get_config()
    orchestrator = MultiAgentOrchestrator(
        redact_pii=False,
        max_feedback_iterations=1
    )
    
    print(f"✓ LLM Provider: {config.llm_provider}")
    print(f"✓ Agents initialized: {len(orchestrator.agent_registry)}")
    
    # Define persona schema
    print("\n" + "-"*80)
    print("Persona Schema")
    print("-"*80)
    
    desired_schema = {
        "name": "string",
        "user_persona": "string",
        "user_context": "string",
        "user_income_usd": "integer"
    }
    
    optional_schema = {
        "occupation": "string",
        "marital_status": "string",
        "gender": "string",
        "key_interests": "list"
    }
    
    print("Required fields:")
    for field in desired_schema.keys():
        print(f"  • {field}")
    
    print("\nOptional fields:")
    for field in optional_schema.keys():
        print(f"  • {field}")
    
    # Create extraction request
    request = RequestSchema(
        request_id="persona-001",
        user_intent="Extract comprehensive user persona including demographics, income, interests, and behavioral context",
        structured_input_file_paths_csv=[csv_file],
        unstructured_input_file_paths=[pdf_file],
        desired_output_schema=desired_schema,
        optional_output_schema=optional_schema
    )
    
    # Execute pipeline
    print("\n" + "="*80)
    print("EXECUTING EXTRACTION PIPELINE")
    print("="*80)
    print("\nThis may take a moment as the system:")
    print("  1. Analyzes your intent and creates an execution plan")
    print("  2. Proposes schemas from structured data")
    print("  3. Extracts data from CSV files")
    print("  4. Analyzes unstructured documents")
    print("  5. Extracts entities and facts")
    print("  6. Synthesizes and validates the final output")
    print()
    
    try:
        response = await orchestrator.execute_request(request)
        
        # Display results
        print("\n" + "="*80)
        print("PERSONA EXTRACTION RESULTS")
        print("="*80)
        
        print(f"\n📊 Status: {response.status.value.upper()}")
        
        if response.output_data:
            print("\n" + "-"*80)
            print("👤 Extracted Persona")
            print("-"*80)
            
            for field, value in response.output_data.items():
                if isinstance(value, list):
                    print(f"\n{field}:")
                    for item in value:
                        print(f"  • {item}")
                else:
                    print(f"{field}: {value}")
        
        # Show confidence scores
        metadata = response.metadata
        if metadata.get("confidence_scores"):
            print("\n" + "-"*80)
            print("📈 Confidence Scores")
            print("-"*80)
            
            scores = metadata["confidence_scores"]
            avg = sum(scores.values()) / len(scores) if scores else 0
            print(f"Average: {avg:.1%}\n")
            
            for field, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
                bar = "█" * int(score * 20)
                print(f"{field:20s} {bar:20s} {score:.1%}")
        
        # Show data sources
        if metadata.get("sources"):
            print("\n" + "-"*80)
            print("📁 Data Sources")
            print("-"*80)
            
            for field, sources in sorted(metadata["sources"].items()):
                source_str = ", ".join(sources)
                print(f"{field}: {source_str}")
        
        # Show validation
        validation = metadata.get("validation", {})
        if validation:
            print("\n" + "-"*80)
            print("✅ Validation")
            print("-"*80)
            
            print(f"Complete: {'Yes' if validation.get('complete') else 'No'}")
            
            if validation.get("missing_fields"):
                print(f"Missing required: {', '.join(validation['missing_fields'])}")
            
            if validation.get("populated_optional"):
                print(f"Populated optional: {', '.join(validation['populated_optional'])}")
        
        # Show execution summary
        exec_plan = metadata.get("execution_plan", {})
        if exec_plan:
            print("\n" + "-"*80)
            print("⚙️  Execution Summary")
            print("-"*80)
            
            pipelines = exec_plan.get("pipelines", [])
            print(f"Pipelines executed: {', '.join(pipelines)}")
            print(f"Total stages: {exec_plan.get('stages_executed', 0)}")
        
        # Show errors if any
        if response.errors:
            print("\n" + "-"*80)
            print("⚠️  Warnings/Errors")
            print("-"*80)
            
            for error in response.errors:
                print(f"  • {error}")
        
        print("\n" + "="*80)
        print("✓ EXTRACTION COMPLETE")
        print("="*80)
        
        return response
        
    except Exception as e:
        print("\n" + "="*80)
        print("❌ EXTRACTION FAILED")
        print("="*80)
        print(f"\nError: {e}")
        
        import traceback
        print("\nFull traceback:")
        traceback.print_exc()
        
        raise


async def main():
    """Main entry point."""
    await extract_persona()


if __name__ == "__main__":
    asyncio.run(main())
