#!/usr/bin/env python3
"""
Integrated End-to-End Persona Extraction Example

This example demonstrates the complete multi-agent pipeline for extracting
persona information from structured (CSV) and unstructured (PDF) data sources.

Usage:
    python integrated_persona_extraction.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.multi_agent_extractor.orchestrator import MultiAgentOrchestrator
from src.multi_agent_extractor.models.schemas import RequestSchema
from src.multi_agent_extractor.config.settings import get_config


async def run_integrated_example():
    """Run the integrated persona extraction example."""
    
    print("\n" + "="*80)
    print("INTEGRATED PERSONA EXTRACTION EXAMPLE")
    print("="*80)
    
    # Configuration
    config = get_config()
    print(f"\n✓ Configuration loaded (LLM Provider: {config.llm_provider})")
    
    # Define input files
    csv_file = "test.csv"
    pdf_file = "person_pdf.pdf"
    
    # Verify files exist
    if not Path(csv_file).exists():
        print(f"\n⚠️  ERROR: {csv_file} not found in current directory")
        return
    if not Path(pdf_file).exists():
        print(f"\n⚠️  ERROR: {pdf_file} not found in current directory")
        return
    
    print(f"✓ Input files found: {csv_file}, {pdf_file}")
    
    # Initialize orchestrator
    print("\n" + "-"*80)
    print("Initializing Multi-Agent Orchestrator")
    print("-"*80)
    
    orchestrator = MultiAgentOrchestrator(
        redact_pii=False,
        max_feedback_iterations=1
    )
    
    print("✓ Orchestrator initialized with all agents:")
    for agent_name in orchestrator.agent_registry.keys():
        print(f"  - {agent_name}")
    
    # Create extraction request
    print("\n" + "-"*80)
    print("Creating Extraction Request")
    print("-"*80)
    
    request = RequestSchema(
        request_id="integrated-example-001",
        user_intent="Extract comprehensive user persona including demographics, income, and interests",
        structured_input_file_paths_csv=[csv_file],
        unstructured_input_file_paths=[pdf_file],
        desired_output_schema={
            "name": "string",
            "user_persona": "string",
            "user_context": "string",
            "user_income_usd": "integer"
        },
        optional_output_schema={
            "occupation": "string",
            "marital_status": "string",
            "gender": "string",
            "key_interests": "list"
        }
    )
    
    print(f"✓ Request created: {request.request_id}")
    print(f"  Intent: {request.user_intent}")
    print(f"  Required fields: {list(request.desired_output_schema.keys())}")
    print(f"  Optional fields: {list(request.optional_output_schema.keys())}")
    
    # Execute pipeline
    print("\n" + "="*80)
    print("EXECUTING MULTI-AGENT PIPELINE")
    print("="*80)
    
    try:
        response = await orchestrator.execute_request(request)
        
        # Display results
        print("\n" + "="*80)
        print("EXTRACTION RESULTS")
        print("="*80)
        
        print(f"\nStatus: {response.status.value.upper()}")
        
        if response.output_data:
            print("\n" + "-"*80)
            print("Extracted Data:")
            print("-"*80)
            for field, value in response.output_data.items():
                if isinstance(value, list):
                    print(f"  {field}:")
                    for item in value:
                        print(f"    - {item}")
                else:
                    print(f"  {field}: {value}")
        
        # Metadata
        metadata = response.metadata
        
        if metadata.get("confidence_scores"):
            print("\n" + "-"*80)
            print("Confidence Scores:")
            print("-"*80)
            scores = metadata["confidence_scores"]
            avg_confidence = sum(scores.values()) / len(scores) if scores else 0
            print(f"  Average: {avg_confidence:.2%}")
            for field, score in sorted(scores.items()):
                print(f"  {field}: {score:.2%}")
        
        if metadata.get("sources"):
            print("\n" + "-"*80)
            print("Data Sources:")
            print("-"*80)
            for field, sources in sorted(metadata["sources"].items()):
                print(f"  {field}: {', '.join(sources)}")
        
        validation = metadata.get("validation", {})
        if validation:
            print("\n" + "-"*80)
            print("Validation:")
            print("-"*80)
            print(f"  Complete: {validation.get('complete', False)}")
            if validation.get("missing_fields"):
                print(f"  Missing required: {validation['missing_fields']}")
            if validation.get("populated_optional"):
                print(f"  Populated optional: {validation['populated_optional']}")
        
        exec_plan = metadata.get("execution_plan", {})
        if exec_plan:
            print("\n" + "-"*80)
            print("Execution Summary:")
            print("-"*80)
            print(f"  Pipelines: {', '.join(exec_plan.get('pipelines', []))}")
            print(f"  Stages executed: {exec_plan.get('stages_executed', 0)}")
        
        if response.errors:
            print("\n" + "-"*80)
            print("Errors:")
            print("-"*80)
            for error in response.errors:
                print(f"  ⚠️  {error}")
        
        print("\n" + "="*80)
        print("✓ PIPELINE EXECUTION COMPLETE")
        print("="*80)
        
        return response
        
    except Exception as e:
        print("\n" + "="*80)
        print("✗ PIPELINE EXECUTION FAILED")
        print("="*80)
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        raise


async def main():
    """Main entry point."""
    await run_integrated_example()


if __name__ == "__main__":
    asyncio.run(main())
