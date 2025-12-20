#!/usr/bin/env python3
"""
Demonstration of the ProcessingModeSelector functionality.

This script shows how the ProcessingModeSelector chooses appropriate processing modes
based on user_id presence, data availability, and extraction intent.
"""

import tempfile
import os
from pathlib import Path

from lightning_extractor.core import (
    ProcessingModeSelector,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    ProcessingMode
)


def create_sample_data(base_path: Path):
    """Create sample data files for demonstration."""
    # Create client/resource directory structure
    client_path = base_path / "demo_client" / "demo_resource"
    client_path.mkdir(parents=True, exist_ok=True)
    
    # Create user-specific data
    user_path = client_path / "user_123"
    user_path.mkdir(exist_ok=True)
    
    # Create sample CSV file for user
    user_csv = user_path / "user_data.csv"
    user_csv.write_text("""name,age,occupation,income
John Doe,35,Software Engineer,95000
""")
    
    # Create sample JSON file for user
    user_json = user_path / "preferences.json"
    user_json.write_text("""{
    "interests": ["technology", "reading", "hiking"],
    "preferred_communication": "email",
    "banking_preferences": {
        "account_type": "premium",
        "notifications": true
    }
}""")
    
    # Create general data (no user-specific directory)
    general_csv = client_path / "general_data.csv"
    general_csv.write_text("""category,description,value
market_trend,tech_sector_growth,15.2
economic_indicator,inflation_rate,3.1
industry_data,software_jobs_growth,8.5
""")
    
    print(f"Created sample data at: {base_path}")
    print(f"User data: {user_path}")
    print(f"General data: {client_path}")


def demo_processing_mode_selection():
    """Demonstrate processing mode selection logic."""
    print("=" * 60)
    print("ProcessingModeSelector Demonstration")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        base_path = Path(temp_dir)
        create_sample_data(base_path)
        
        # Initialize ProcessingModeSelector
        selector = ProcessingModeSelector(
            base_data_path=str(base_path),
            client_id="demo_client",
            resource_id="demo_resource"
        )
        
        # Create desired output schema
        desired_output = DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="User's full name", data_type="string"),
                "user_persona": FieldSpec(description="User persona classification", data_type="string"),
                "user_context": FieldSpec(description="User context and background", data_type="string"),
                "user_income_usd": FieldSpec(description="User's annual income in USD", data_type="float")
            },
            optional_fields={
                "occupation": FieldSpec(description="User's occupation", data_type="string"),
                "interests": FieldSpec(description="User's interests", data_type="array")
            },
            derived_fields={
                "income_category": DerivedFieldSpec(
                    description="Income category based on salary",
                    calculation="'high' if user_income_usd > 80000 else 'medium' if user_income_usd > 50000 else 'low'",
                    source_fields=["user_income_usd"],
                    data_type="string"
                )
            }
        )
        
        print("\n1. Testing USER_ISOLATED mode (user_id provided, data exists)")
        print("-" * 50)
        
        request1 = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_123",
            sector="banking"
        )
        
        mode1 = selector.select_mode(request1)
        print(f"Selected mode: {mode1}")
        print(f"Description: {selector.get_mode_description(mode1)}")
        
        strategy1 = selector.get_processing_strategy(mode1, request1)
        print(f"Data path: {strategy1['data_path']}")
        print(f"Isolation enabled: {strategy1['isolation_enabled']}")
        print(f"Cache key prefix: {strategy1['cache_key_prefix']}")
        
        context1 = selector.create_processing_context(request1, mode1)
        print(f"Processing context created with request_id: {context1.request_id}")
        
        print("\n2. Testing GENERAL_WITH_WARNING mode (user_id provided, no data)")
        print("-" * 50)
        
        request2 = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            user_id="user_456",  # User that doesn't exist
            sector="banking"
        )
        
        mode2 = selector.select_mode(request2)
        print(f"Selected mode: {mode2}")
        print(f"Description: {selector.get_mode_description(mode2)}")
        
        strategy2 = selector.get_processing_strategy(mode2, request2)
        print(f"Data path: {strategy2['data_path']}")
        print(f"Warning: {strategy2.get('warning', 'None')}")
        
        print("\n3. Testing GENERAL mode (no user_id provided)")
        print("-" * 50)
        
        request3 = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=desired_output,
            sector="banking"
        )
        
        mode3 = selector.select_mode(request3)
        print(f"Selected mode: {mode3}")
        print(f"Description: {selector.get_mode_description(mode3)}")
        
        strategy3 = selector.get_processing_strategy(mode3, request3)
        print(f"Data path: {strategy3['data_path']}")
        print(f"Isolation enabled: {strategy3['isolation_enabled']}")
        
        print("\n4. Testing GENERAL mode for knowledge_graph intent")
        print("-" * 50)
        
        kg_desired_output = DesiredOutputSchema(
            required_fields={
                "entities": FieldSpec(description="Extracted entities", data_type="array"),
                "relationships": FieldSpec(description="Entity relationships", data_type="array")
            }
        )
        
        request4 = SimpleExtractionRequest(
            extraction_intent="knowledge_graph",
            desired_output=kg_desired_output,
            user_id="user_123"  # Even with user_id, should use GENERAL for knowledge graphs
        )
        
        mode4 = selector.select_mode(request4)
        print(f"Selected mode: {mode4}")
        print(f"Description: {selector.get_mode_description(mode4)}")
        print(f"Note: Knowledge graph intent overrides user_id for comprehensive analysis")
        
        print("\n5. Testing mode validation")
        print("-" * 50)
        
        # Test valid mode
        is_valid = selector.validate_mode_requirements(ProcessingMode.USER_ISOLATED, request1)
        print(f"USER_ISOLATED mode valid for request with user_id and data: {is_valid}")
        
        # Test invalid mode
        is_invalid = selector.validate_mode_requirements(ProcessingMode.USER_ISOLATED, request3)
        print(f"USER_ISOLATED mode valid for request without user_id: {is_invalid}")
        
        print("\n6. Data path examples")
        print("-" * 50)
        
        user_path = selector.get_data_path_for_mode(ProcessingMode.USER_ISOLATED, "user_123")
        general_path = selector.get_data_path_for_mode(ProcessingMode.GENERAL)
        
        print(f"User-isolated path: {user_path}")
        print(f"General processing path: {general_path}")
        
        print("\n" + "=" * 60)
        print("Demonstration completed successfully!")
        print("=" * 60)


if __name__ == "__main__":
    demo_processing_mode_selection()