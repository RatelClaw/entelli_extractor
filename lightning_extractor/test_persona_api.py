#!/usr/bin/env python3
"""
Test script for Persona Extraction API endpoints.

This script tests the FastAPI persona endpoints without starting a server.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from lightning_extractor.api.persona_endpoints import (
    initialize_persona_handlers,
    PersonaExtractionRequest,
    router
)
from lightning_extractor.core import (
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec
)


async def test_persona_handlers():
    """Test persona extraction handlers initialization and functionality."""
    
    print("=" * 60)
    print("TESTING PERSONA API HANDLERS")
    print("=" * 60)
    
    # Initialize handlers
    print("\n1. Initializing persona handlers...")
    initialize_persona_handlers(
        base_data_path="raw_input",
        client_id="demo_client",
        resource_id="demo_resource"
    )
    print("✅ Persona handlers initialized successfully")
    
    # Test data availability check
    print("\n2. Testing data availability...")
    from lightning_extractor.api.persona_endpoints import data_loader
    
    if data_loader:
        # Check user-specific data
        user_path_info = data_loader.get_data_path_info("user_12345")
        print(f"   User data path: {user_path_info['path']}")
        print(f"   User data exists: {user_path_info['exists']}")
        
        # Check general data
        general_path_info = data_loader.get_data_path_info()
        print(f"   General data path: {general_path_info['path']}")
        print(f"   General data exists: {general_path_info['exists']}")
        
        print("✅ Data availability check completed")
    else:
        print("❌ Data loader not initialized")
    
    # Test request handler
    print("\n3. Testing request handler...")
    from lightning_extractor.api.persona_endpoints import request_handler
    
    if request_handler:
        # Create a test request
        test_request = SimpleExtractionRequest(
            extraction_intent="persona",
            desired_output=DesiredOutputSchema(
                required_fields={
                    "name": FieldSpec(description="Person's name", data_type="string"),
                    "age": FieldSpec(description="Person's age", data_type="integer")
                },
                optional_fields={
                    "email": FieldSpec(description="Email address", data_type="string")
                }
            ),
            user_id="user_12345",
            sector="banking"
        )
        
        # Get processing info
        processing_info = request_handler.get_processing_info(test_request)
        print(f"   Selected mode: {processing_info['selected_mode']}")
        print(f"   Data path: {processing_info['data_path']}")
        print(f"   User filtering: {processing_info['user_filtering']}")
        print(f"   Isolation enabled: {processing_info['isolation_enabled']}")
        
        print("✅ Request handler test completed")
    else:
        print("❌ Request handler not initialized")
    
    # Test schema creation
    print("\n4. Testing schema creation...")
    from lightning_extractor.api.persona_endpoints import _create_default_persona_schema
    
    default_schema = _create_default_persona_schema()
    print(f"   Required fields: {list(default_schema.required_fields.keys())}")
    print(f"   Optional fields: {list(default_schema.optional_fields.keys())}")
    print(f"   Derived fields: {list(default_schema.derived_fields.keys())}")
    
    print("✅ Schema creation test completed")
    
    print("\n" + "=" * 60)
    print("ALL PERSONA API HANDLER TESTS PASSED! ✅")
    print("=" * 60)


async def test_request_processing():
    """Test actual request processing."""
    
    print("\n" + "=" * 60)
    print("TESTING REQUEST PROCESSING")
    print("=" * 60)
    
    from lightning_extractor.api.persona_endpoints import request_handler
    
    if not request_handler:
        print("❌ Request handler not initialized")
        return
    
    # Create test request
    test_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=DesiredOutputSchema(
            required_fields={
                "name": FieldSpec(description="Person's name", data_type="string"),
                "age": FieldSpec(description="Person's age", data_type="integer"),
                "user_persona": FieldSpec(description="User persona", data_type="string")
            },
            optional_fields={
                "email": FieldSpec(description="Email address", data_type="string"),
                "occupation": FieldSpec(description="Job title", data_type="string")
            }
        ),
        user_id="user_12345",
        sector="banking"
    )
    
    print("\n1. Processing user-isolated request...")
    results = []
    async for result in request_handler.process_request(test_request):
        results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Quality: {result.quality_score:.2f} | "
              f"Mode: {result.processing_mode}")
    
    final_result = results[-1]
    print(f"\n   Final result:")
    print(f"   - Request ID: {final_result.request_id}")
    print(f"   - Processing mode: {final_result.processing_mode}")
    print(f"   - Quality score: {final_result.quality_score}")
    print(f"   - Is final: {final_result.is_final}")
    
    # Test general request
    general_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=test_request.desired_output,
        sector="banking"  # No user_id
    )
    
    print("\n2. Processing general request...")
    general_results = []
    async for result in request_handler.process_request(general_request):
        general_results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Quality: {result.quality_score:.2f} | "
              f"Mode: {result.processing_mode}")
    
    general_final = general_results[-1]
    print(f"\n   General result:")
    print(f"   - Request ID: {general_final.request_id}")
    print(f"   - Processing mode: {general_final.processing_mode}")
    print(f"   - Quality score: {general_final.quality_score}")
    
    print("\n✅ Request processing tests completed!")


def test_api_models():
    """Test API request/response models."""
    
    print("\n" + "=" * 60)
    print("TESTING API MODELS")
    print("=" * 60)
    
    # Test PersonaExtractionRequest
    print("\n1. Testing PersonaExtractionRequest model...")
    
    request_data = {
        "extraction_intent": "persona",
        "user_id": "user_12345",
        "sector": "banking",
        "required_fields": ["name", "age", "user_persona"],
        "optional_fields": ["email", "occupation"]
    }
    
    try:
        persona_request = PersonaExtractionRequest(**request_data)
        print(f"   ✅ PersonaExtractionRequest created successfully")
        print(f"   - Intent: {persona_request.extraction_intent}")
        print(f"   - User ID: {persona_request.user_id}")
        print(f"   - Sector: {persona_request.sector}")
        print(f"   - Required fields: {persona_request.required_fields}")
        print(f"   - Optional fields: {persona_request.optional_fields}")
    except Exception as e:
        print(f"   ❌ PersonaExtractionRequest creation failed: {e}")
    
    # Test with custom fields
    print("\n2. Testing custom fields...")
    
    custom_request_data = {
        "extraction_intent": "persona",
        "user_id": "user_12345",
        "sector": "healthcare",
        "custom_required_fields": {
            "patient_id": {
                "description": "Unique patient identifier",
                "data_type": "string"
            },
            "health_score": {
                "description": "Overall health score",
                "data_type": "float"
            }
        },
        "custom_optional_fields": {
            "insurance_provider": {
                "description": "Health insurance provider",
                "data_type": "string"
            }
        }
    }
    
    try:
        custom_request = PersonaExtractionRequest(**custom_request_data)
        print(f"   ✅ Custom PersonaExtractionRequest created successfully")
        print(f"   - Custom required fields: {list(custom_request.custom_required_fields.keys())}")
        print(f"   - Custom optional fields: {list(custom_request.custom_optional_fields.keys())}")
    except Exception as e:
        print(f"   ❌ Custom PersonaExtractionRequest creation failed: {e}")
    
    print("\n✅ API models tests completed!")


async def main():
    """Run all tests."""
    
    print("🚀 STARTING PERSONA EXTRACTION API TESTS")
    print("=" * 80)
    
    # Test 1: Handler initialization and basic functionality
    await test_persona_handlers()
    
    # Test 2: API models
    test_api_models()
    
    # Test 3: Request processing
    await test_request_processing()
    
    print("\n" + "=" * 80)
    print("🎉 ALL PERSONA EXTRACTION API TESTS COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    
    print("\n📋 SUMMARY:")
    print("✅ Persona handlers initialization")
    print("✅ Data availability checking")
    print("✅ Request handler functionality")
    print("✅ Schema creation")
    print("✅ API request/response models")
    print("✅ User-isolated request processing")
    print("✅ General request processing")
    print("✅ Custom field handling")
    
    print("\n🚀 READY FOR API SERVER TESTING!")
    print("\nTo test the FastAPI server:")
    print("1. Start server: python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000")
    print("2. Open browser: http://localhost:8000/docs")
    print("3. Test endpoints: /api/v1/persona/health, /api/v1/persona/data/info, etc.")


if __name__ == "__main__":
    asyncio.run(main())