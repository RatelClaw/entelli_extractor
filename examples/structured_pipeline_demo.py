"""
Demo script for the Structured Data Processing Pipeline.

This demonstrates the Schema Proposal Agent and Structured Data Extraction Agent
working together to analyze and extract data from CSV and JSON files.
"""

import asyncio
import json
import tempfile
from pathlib import Path

from src.multi_agent_extractor.agents import (
    SchemaProposalAgent,
    StructuredDataExtractionAgent
)
from src.multi_agent_extractor.llm.factory import LLMProviderFactory
from src.multi_agent_extractor.config import get_config


async def main():
    """Run the structured pipeline demo."""
    print("=" * 60)
    print("Structured Data Processing Pipeline Demo")
    print("=" * 60)
    
    # Initialize configuration
    config = get_config()
    
    # Create LLM provider
    try:
        llm_provider = LLMProviderFactory.create_provider(config=config)
        print(f"✓ Initialized LLM provider: {llm_provider.get_provider_name()}")
    except Exception as e:
        print(f"✗ Failed to initialize LLM provider: {e}")
        print("  Make sure GEMINI_API_KEY is set in your .env file")
        return
    
    # Create sample CSV data
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        csv_file = f.name
        f.write("name,age,email,city\n")
        f.write("John Doe,30,john@example.com,New York\n")
        f.write("Jane Smith,25,jane@example.com,San Francisco\n")
        f.write("Bob Johnson,35,bob@example.com,Chicago\n")
    
    # Create sample JSON data
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json_file = f.name
        json.dump([
            {"full_name": "Alice Brown", "age": 28, "location": "Boston"},
            {"full_name": "Charlie Davis", "age": 32, "location": "Seattle"}
        ], f)
    
    print(f"\n✓ Created sample CSV file: {csv_file}")
    print(f"✓ Created sample JSON file: {json_file}")
    
    # Define user intent and output schema
    intent = "Extract person information including names, ages, and locations"
    output_schema = {
        "person_name": "string",
        "person_age": "integer",
        "location": "string"
    }
    
    print(f"\nUser Intent: {intent}")
    print(f"Output Schema: {json.dumps(output_schema, indent=2)}")
    
    # Step 1: Schema Proposal
    print("\n" + "=" * 60)
    print("Step 1: Schema Proposal")
    print("=" * 60)
    
    schema_agent = SchemaProposalAgent(llm_provider=llm_provider)
    
    try:
        proposed_schema = await schema_agent.propose_schema(
            csv_files=[csv_file],
            json_files=[json_file],
            intent=intent,
            output_schema=output_schema
        )
        
        print(f"\n✓ Proposed Schema (confidence: {proposed_schema.confidence:.2f}):")
        print(f"  Fields: {list(proposed_schema.fields.keys())}")
        print(f"\n  Source Mappings:")
        for field, sources in proposed_schema.source_mappings.items():
            print(f"    {field}: {sources}")
    
    except Exception as e:
        print(f"\n✗ Schema proposal failed: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # Step 2: Data Extraction
    print("\n" + "=" * 60)
    print("Step 2: Data Extraction")
    print("=" * 60)
    
    extraction_agent = StructuredDataExtractionAgent()
    
    try:
        extracted_data = await extraction_agent.extract(
            proposed_schema=proposed_schema,
            csv_files=[csv_file],
            json_files=[json_file],
            intent=intent,
            output_schema=output_schema
        )
        
        print(f"\n✓ Extracted Data:")
        for field, value in extracted_data.items():
            print(f"  {field}: {value}")
    
    except Exception as e:
        print(f"\n✗ Data extraction failed: {e}")
        import traceback
        traceback.print_exc()
    
    # Cleanup
    Path(csv_file).unlink()
    Path(json_file).unlink()
    
    print("\n" + "=" * 60)
    print("Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
