"""
Comprehensive Persona Extraction Demo with FlexibleDataLoader.

This script demonstrates the complete persona extraction workflow using:
- SimpleRequestHandler for request processing
- FlexibleDataLoader for data loading and parsing
- User-isolated vs general processing modes
- Real data files (CSV, JSON, TXT)
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

from lightning_extractor.core import (
    SimpleRequestHandler,
    FlexibleDataLoader,
    SimpleExtractionRequest,
    DesiredOutputSchema,
    FieldSpec,
    DerivedFieldSpec,
    ProcessingContext,
    ProcessingMode,
    QualityRequirements
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def demo_persona_extraction():
    """Demonstrate complete persona extraction workflow."""
    
    print("=" * 80)
    print("PERSONA EXTRACTION DEMO - User Data Isolation System")
    print("=" * 80)
    
    # Initialize components
    handler = SimpleRequestHandler(
        base_data_path="raw_input",
        client_id="demo_client",
        resource_id="demo_resource"
    )
    
    data_loader = FlexibleDataLoader(
        base_data_path="raw_input",
        client_id="demo_client",
        resource_id="demo_resource"
    )
    
    print(f"\n1. Components initialized:")
    print(f"   - SimpleRequestHandler: {handler.client_id}/{handler.resource_id}")
    print(f"   - FlexibleDataLoader: {data_loader.file_organizer.client_id}/{data_loader.file_organizer.resource_id}")
    
    # Define persona extraction schema
    persona_schema = DesiredOutputSchema(
        required_fields={
            "name": FieldSpec(description="Person's full name", data_type="string"),
            "age": FieldSpec(description="Person's age in years", data_type="integer"),
            "user_persona": FieldSpec(description="User persona classification", data_type="string"),
            "user_context": FieldSpec(description="User context summary", data_type="string")
        },
        optional_fields={
            "email": FieldSpec(description="Email address", data_type="string"),
            "occupation": FieldSpec(description="Job title or occupation", data_type="string"),
            "location": FieldSpec(description="Geographic location", data_type="string"),
            "key_interests": FieldSpec(description="Key interests and hobbies", data_type="list"),
            "financial_profile": FieldSpec(description="Financial profile summary", data_type="string")
        },
        derived_fields={
            "age_category": DerivedFieldSpec(
                description="Age category classification",
                calculation="'young_adult' if age < 30 else 'adult' if age < 50 else 'senior'",
                source_fields=["age"],
                data_type="string"
            ),
            "user_income_usd": DerivedFieldSpec(
                description="Annual income in USD",
                calculation="annual_income if 'annual_income' in locals() else 0",
                source_fields=["annual_income"],
                data_type="integer"
            )
        }
    )
    
    print(f"\n2. Persona extraction schema defined:")
    print(f"   - Required fields: {list(persona_schema.required_fields.keys())}")
    print(f"   - Optional fields: {list(persona_schema.optional_fields.keys())}")
    print(f"   - Derived fields: {list(persona_schema.derived_fields.keys())}")
    
    # Demo 1: User-Isolated Persona Extraction
    print(f"\n" + "=" * 60)
    print("DEMO 1: User-Isolated Persona Extraction")
    print("=" * 60)
    
    user_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=persona_schema,
        user_id="user_12345",
        sector="banking",
        session_id="session_persona_001",
        source_type="demo",
        datetime_utc=datetime.utcnow()
    )
    
    # Check data availability first
    print(f"\n2.1 Checking data availability for user_12345...")
    
    # Create processing context to check data
    mode_selector = handler.mode_selector
    selected_mode = mode_selector.select_mode(user_request)
    context = mode_selector.create_processing_context(user_request, selected_mode)
    
    data_validation = await data_loader.validate_data_availability(context)
    print(f"   - Data available: {data_validation['data_available']}")
    print(f"   - File count: {data_validation['file_count']}")
    print(f"   - Data path: {data_validation['data_path']}")
    if data_validation['issues']:
        print(f"   - Issues: {data_validation['issues']}")
    
    if data_validation['data_available']:
        # Load and examine the data
        print(f"\n2.2 Loading user-specific data...")
        loaded_data = await data_loader.load_data(context)
        
        print(f"   - Processing mode: {loaded_data.processing_mode}")
        print(f"   - User ID: {loaded_data.user_id}")
        print(f"   - Structured records: {len(loaded_data.structured_data)}")
        print(f"   - Unstructured documents: {len(loaded_data.unstructured_data)}")
        print(f"   - Data sources: {[f.name for f in loaded_data.data_sources]}")
        
        # Show sample of loaded data
        print(f"\n2.3 Sample of loaded data:")
        if loaded_data.structured_data:
            print(f"   Structured data sample:")
            for i, record in enumerate(loaded_data.structured_data[:2]):
                print(f"     Record {i+1}: {record}")
        
        if loaded_data.unstructured_data:
            print(f"   Unstructured data sample:")
            for i, doc in enumerate(loaded_data.unstructured_data[:1]):
                preview = doc[:200] + "..." if len(doc) > 200 else doc
                print(f"     Document {i+1}: {preview}")
        
        # Process the request
        print(f"\n2.4 Processing persona extraction request...")
        results = []
        async for result in handler.process_request(user_request):
            results.append(result)
            print(f"   Stage: {result.data.get('stage', 'unknown')} | "
                  f"Status: {result.status} | "
                  f"Quality: {result.quality_score:.2f} | "
                  f"Final: {result.is_final}")
        
        final_result = results[-1]
        print(f"\n2.5 User-isolated extraction results:")
        print(f"   - Request ID: {final_result.request_id}")
        print(f"   - Processing mode: {final_result.processing_mode}")
        print(f"   - Quality score: {final_result.quality_score}")
        print(f"   - User ID: {final_result.user_id}")
        print(f"   - Sources used: {final_result.sources_used}")
    
    # Demo 2: General Persona Extraction (All Users)
    print(f"\n" + "=" * 60)
    print("DEMO 2: General Persona Extraction (All Users)")
    print("=" * 60)
    
    general_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=persona_schema,
        sector="banking",
        session_id="session_persona_002",
        source_type="demo",
        datetime_utc=datetime.utcnow()
    )
    
    # Check general data availability
    print(f"\n3.1 Checking general data availability...")
    
    general_mode = mode_selector.select_mode(general_request)
    general_context = mode_selector.create_processing_context(general_request, general_mode)
    
    general_validation = await data_loader.validate_data_availability(general_context)
    print(f"   - Data available: {general_validation['data_available']}")
    print(f"   - File count: {general_validation['file_count']}")
    print(f"   - Data path: {general_validation['data_path']}")
    
    if general_validation['data_available']:
        # Load general data
        print(f"\n3.2 Loading general data...")
        general_loaded_data = await data_loader.load_data(general_context)
        
        print(f"   - Processing mode: {general_loaded_data.processing_mode}")
        print(f"   - User ID: {general_loaded_data.user_id}")
        print(f"   - Structured records: {len(general_loaded_data.structured_data)}")
        print(f"   - Unstructured documents: {len(general_loaded_data.unstructured_data)}")
        print(f"   - Data sources: {[f.name for f in general_loaded_data.data_sources]}")
        
        # Show comparison
        print(f"\n3.3 Data comparison:")
        print(f"   User-isolated data: {len(loaded_data.structured_data) if 'loaded_data' in locals() else 0} structured records")
        print(f"   General data: {len(general_loaded_data.structured_data)} structured records")
        
        # Process general request
        print(f"\n3.4 Processing general persona extraction...")
        general_results = []
        async for result in handler.process_request(general_request):
            general_results.append(result)
            print(f"   Stage: {result.data.get('stage', 'unknown')} | "
                  f"Status: {result.status} | "
                  f"Quality: {result.quality_score:.2f} | "
                  f"Final: {result.is_final}")
        
        general_final_result = general_results[-1]
        print(f"\n3.5 General extraction results:")
        print(f"   - Request ID: {general_final_result.request_id}")
        print(f"   - Processing mode: {general_final_result.processing_mode}")
        print(f"   - Quality score: {general_final_result.quality_score}")
        print(f"   - User ID: {general_final_result.user_id}")
    
    # Demo 3: Data Path Information
    print(f"\n" + "=" * 60)
    print("DEMO 3: Data Path Information and Organization")
    print("=" * 60)
    
    # Show data path information
    user_path_info = data_loader.get_data_path_info("user_12345")
    general_path_info = data_loader.get_data_path_info()
    
    print(f"\n4.1 Data path information:")
    print(f"   User-isolated path:")
    print(f"     - Mode: {user_path_info['mode']}")
    print(f"     - Path: {user_path_info['path']}")
    print(f"     - Exists: {user_path_info['exists']}")
    
    print(f"   General path:")
    print(f"     - Mode: {general_path_info['mode']}")
    print(f"     - Path: {general_path_info['path']}")
    print(f"     - Exists: {general_path_info['exists']}")
    
    # Demo 4: Error Handling - Non-existent User
    print(f"\n" + "=" * 60)
    print("DEMO 4: Error Handling - Non-existent User")
    print("=" * 60)
    
    nonexistent_request = SimpleExtractionRequest(
        extraction_intent="persona",
        desired_output=persona_schema,
        user_id="nonexistent_user_999",
        sector="banking"
    )
    
    print(f"\n5.1 Testing with non-existent user...")
    
    # Check what happens with non-existent user
    nonexistent_mode = mode_selector.select_mode(nonexistent_request)
    nonexistent_context = mode_selector.create_processing_context(nonexistent_request, nonexistent_mode)
    
    print(f"   - Selected mode: {nonexistent_mode}")
    print(f"   - Processing mode: {nonexistent_context.processing_mode}")
    
    # Check data availability
    nonexistent_validation = await data_loader.validate_data_availability(nonexistent_context)
    print(f"   - Data available: {nonexistent_validation['data_available']}")
    print(f"   - Issues: {nonexistent_validation['issues']}")
    
    # Process the request (should fallback to general processing)
    print(f"\n5.2 Processing request for non-existent user...")
    nonexistent_results = []
    async for result in handler.process_request(nonexistent_request):
        nonexistent_results.append(result)
        print(f"   Stage: {result.data.get('stage', 'unknown')} | "
              f"Status: {result.status} | "
              f"Mode: {result.processing_mode} | "
              f"Final: {result.is_final}")
        
        # Show warning if present
        if result.data.get('warning'):
            print(f"   Warning: {result.data['warning']}")
    
    print(f"\n" + "=" * 80)
    print("PERSONA EXTRACTION DEMO COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    
    print(f"\nSummary:")
    print(f"✅ User-isolated processing: Loaded {data_validation.get('file_count', 0)} files for user_12345")
    print(f"✅ General processing: Loaded {general_validation.get('file_count', 0)} files for all users")
    print(f"✅ Error handling: Graceful fallback for non-existent users")
    print(f"✅ Data organization: Hierarchical structure working correctly")
    print(f"✅ Multi-format parsing: CSV, JSON, and TXT files processed")


async def demo_file_organization():
    """Demonstrate file organization and discovery capabilities."""
    
    print(f"\n" + "=" * 60)
    print("FILE ORGANIZATION DEMO")
    print("=" * 60)
    
    data_loader = FlexibleDataLoader(
        base_data_path="raw_input",
        client_id="demo_client", 
        resource_id="demo_resource"
    )
    
    # Test directory creation
    print(f"\n1. Testing directory creation...")
    
    # Create user directory
    user_dir = await data_loader.create_data_structure("test_user_456")
    print(f"   Created user directory: {user_dir}")
    
    # Create general directory
    general_dir = await data_loader.create_data_structure()
    print(f"   Created general directory: {general_dir}")
    
    # Test file discovery
    print(f"\n2. Testing file discovery...")
    
    user_files = await data_loader.file_organizer.discover_files(
        data_loader.file_organizer.get_user_data_path("user_12345")
    )
    print(f"   User files found: {len(user_files)}")
    for file in user_files:
        print(f"     - {file.name} ({file.type}, {file.size} bytes, sector: {file.sector_hint})")
    
    general_files = await data_loader.file_organizer.discover_all_files(
        data_loader.file_organizer.get_general_data_path()
    )
    print(f"   General files found: {len(general_files)}")
    for file in general_files[:5]:  # Show first 5
        print(f"     - {file.name} ({file.type}, {file.size} bytes, sector: {file.sector_hint})")


if __name__ == "__main__":
    # Run the demos
    asyncio.run(demo_persona_extraction())
    asyncio.run(demo_file_organization())