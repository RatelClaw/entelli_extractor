"""
Demo script for SimpleRequestHandler functionality.

This script demonstrates how to use the SimpleRequestHandler for processing
simple extraction requests with minimal parameters and automatic mode selection.
"""

import asyncio
import logging
from pathlib import Path
from datetime import datetime

from lightning_extractor.core import (
    SimpleRequestHandler,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    ProcessingMode
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def demo_simple_request_handler():
    """Demonstrate SimpleRequestHandler functionality."""
    
    print("=" * 80)
    print("SimpleRequestHandler Demo")
    print("=" * 80)
    
    # Initialize the handler
    handler = SimpleRequestHandler(
        base_data_path="demo_data",
        client_id="demo_client",
        resource_id="demo_resource"
    )
    
    print(f"\n1. Handler initialized with:")
    print(f"   - Base data path: {handler.base_data_path}")
    print(f"   - Client ID: {handler.client_id}")
    print(f"   - Resource ID: {handler.resource_id}")
    
    # Show supported intents and sectors
    print(f"\n2. Supported extraction intents: {handler.get_supported_intents()}")
    print(f"   Supported sectors: {handler.get_supported_sectors()}")
    
    # Create a sample desired output schema
    desired_output = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="Person's full name", data_type="string"),
            "age": FieldSpec(description="Person's age in years", data_type="integer"),
            "user_persona": FieldSpec(description="User persona classification", data_type="string")
        },
        optional_fields={
            "email": FieldSpec(description="Email address", data_type="string"),
            "occupation": FieldSpec(description="Job title or occupation", data_type="string"),
            "location": FieldSpec(description="Geographic location", data_type="string")
        },
        derived_fields={
            "age_category": DerivedFieldSpec(
                description="Age category classification",
                calculation="'adult' if age >= 18 else 'minor'",
                source_fields=["age"],
                data_type="string"
            ),
            "user_context": DerivedFieldSpec(
                description="Combined user context",
                calculation="f'{name} ({age} years old, {occupation})' if occupation else f'{name} ({age} years old)'",
                source_fields=["name", "age", "occupation"],
                data_type="string"
            )
        }
    )
    
    print(f"\n3. Created desired output schema with:")
    print(f"   - Required fields: {list(desired_output.required_fields.keys())}")
    print(f"   - Optional fields: {list(desired_output.optional_fields.keys())}")
    print(f"   - Derived fields: {list(desired_output.derived_fields.keys())}")
    
    # Demo 1: Request with user_id (user-isolated processing)
    print(f"\n" + "=" * 60)
    print("DEMO 1: User-Isolated Processing (with user_id)")
    print("=" * 60)
    
    user_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=desired_output,
        user_id="user_12345",
        sector="healthcare",
        session_id="session_abc123",
        source_type="web",
        event_id="event_xyz789",
        datetime_utc=datetime.utcnow(),
        org_id="org_demo"
    )
    
    # Get processing info without actually processing
    processing_info = handler.get_processing_info(user_request)
    print(f"\nProcessing info for user request:")
    print(f"   - Selected mode: {processing_info['selected_mode']}")
    print(f"   - Mode description: {processing_info['mode_description']}")
    print(f"   - Data path: {processing_info['data_path']}")
    print(f"   - User filtering: {processing_info['user_filtering']}")
    print(f"   - Isolation enabled: {processing_info['isolation_enabled']}")
    if processing_info.get('warning'):
        print(f"   - Warning: {processing_info['warning']}")
    
    # Process the request
    print(f"\nProcessing user request...")
    results = []
    async for result in handler.process_request(user_request):
        results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Quality: {result.quality_score:.2f} | "
              f"Final: {result.is_final}")
    
    final_result = results[-1]
    print(f"\nFinal result for user request:")
    print(f"   - Request ID: {final_result.request_id}")
    print(f"   - Processing mode: {final_result.processing_mode}")
    print(f"   - Quality score: {final_result.quality_score}")
    print(f"   - Execution time: {final_result.execution_time}s")
    
    # Demo 2: Request without user_id (general processing)
    print(f"\n" + "=" * 60)
    print("DEMO 2: General Processing (without user_id)")
    print("=" * 60)
    
    general_request = SimpleExtractionRequest(
        extraction_intent="knowledge_graph",
        desired_output=desired_output,
        sector="finance",
        session_id="session_def456",
        source_type="api",
        datetime_utc=datetime.utcnow()
    )
    
    # Get processing info
    processing_info = handler.get_processing_info(general_request)
    print(f"\nProcessing info for general request:")
    print(f"   - Selected mode: {processing_info['selected_mode']}")
    print(f"   - Mode description: {processing_info['mode_description']}")
    print(f"   - Data path: {processing_info['data_path']}")
    print(f"   - User filtering: {processing_info['user_filtering']}")
    print(f"   - Isolation enabled: {processing_info['isolation_enabled']}")
    
    # Process the request
    print(f"\nProcessing general request...")
    results = []
    async for result in handler.process_request(general_request):
        results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Quality: {result.quality_score:.2f} | "
              f"Final: {result.is_final}")
    
    final_result = results[-1]
    print(f"\nFinal result for general request:")
    print(f"   - Request ID: {final_result.request_id}")
    print(f"   - Processing mode: {final_result.processing_mode}")
    print(f"   - Quality score: {final_result.quality_score}")
    print(f"   - Execution time: {final_result.execution_time}s")
    
    # Demo 3: Request with user_id but no user data (fallback to general)
    print(f"\n" + "=" * 60)
    print("DEMO 3: Fallback Processing (user_id provided but no user data)")
    print("=" * 60)
    
    fallback_request = SimpleExtractionRequest(
        extraction_intent="financial",
        desired_output=desired_output,
        user_id="nonexistent_user_999",
        sector="banking",
        datetime_utc=datetime.utcnow()
    )
    
    # Get processing info
    processing_info = handler.get_processing_info(fallback_request)
    print(f"\nProcessing info for fallback request:")
    print(f"   - Selected mode: {processing_info['selected_mode']}")
    print(f"   - Mode description: {processing_info['mode_description']}")
    print(f"   - Data path: {processing_info['data_path']}")
    if processing_info.get('warning'):
        print(f"   - Warning: {processing_info['warning']}")
    
    # Process the request
    print(f"\nProcessing fallback request...")
    results = []
    async for result in handler.process_request(fallback_request):
        results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Quality: {result.quality_score:.2f} | "
              f"Final: {result.is_final}")
        
        # Show warning if present
        if result.data.get('warning'):
            print(f"   Warning: {result.data['warning']}")
    
    final_result = results[-1]
    print(f"\nFinal result for fallback request:")
    print(f"   - Request ID: {final_result.request_id}")
    print(f"   - Processing mode: {final_result.processing_mode}")
    print(f"   - Quality score: {final_result.quality_score}")
    
    # Demo 4: Error handling
    print(f"\n" + "=" * 60)
    print("DEMO 4: Error Handling (invalid request)")
    print("=" * 60)
    
    try:
        invalid_request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=DesiredOutputSchema(
                required_fields={},  # No required fields - will cause validation error
                optional_fields={
                    "email": FieldSpec(description="Email", data_type="string")
                }
            )
        )
        
        print(f"\nProcessing invalid request (no required fields)...")
        results = []
        async for result in handler.process_request(invalid_request):
            results.append(result)
            print(f"   Status: {result.status} | Error: {result.data.get('error', 'None')}")
            
    except Exception as e:
        print(f"   Caught expected error: {type(e).__name__}: {e}")
    
    print(f"\n" + "=" * 80)
    print("Demo completed successfully!")
    print("=" * 80)


async def demo_mode_compatibility():
    """Demonstrate mode compatibility validation."""
    
    print(f"\n" + "=" * 60)
    print("MODE COMPATIBILITY DEMO")
    print("=" * 60)
    
    handler = SimpleRequestHandler()
    
    # Create test requests
    user_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="Name", data_type="string")
            }
        ),
        user_id="test_user"
    )
    
    general_request = SimpleExtractionRequest(
        extraction_intent="knowledge_graph",
        desired_output=DesiredOutputSchema(
            required_fields={
                "entities": FieldSpec(description="Entities", data_type="list")
            }
        )
    )
    
    # Test mode compatibility
    modes_to_test = [ProcessingMode.USER_ISOLATED, ProcessingMode.GENERAL, ProcessingMode.GENERAL_WITH_WARNING]
    
    for mode in modes_to_test:
        user_compatible = handler.validate_mode_compatibility(user_request, mode)
        general_compatible = handler.validate_mode_compatibility(general_request, mode)
        
        print(f"\nMode: {mode.value}")
        print(f"   - Compatible with user request: {user_compatible}")
        print(f"   - Compatible with general request: {general_compatible}")


if __name__ == "__main__":
    # Run the demos
    asyncio.run(demo_simple_request_handler())
    asyncio.run(demo_mode_compatibility())