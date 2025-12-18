#!/usr/bin/env python3
"""
Demo script showing the Request Orchestrator in action.

This demonstrates the core orchestration functionality including:
- Unique ID generation
- Intent and sector analysis
- Request routing and streaming results
"""

import asyncio
import json
from lightning_extractor.core.models import (
    ExtractionRequest,
    ExtractionIntent,
    TargetSector,
    DataSources,
    StructuredSource,
    UnstructuredSource,
    SourceType,
    PerformanceRequirements
)
from lightning_extractor.orchestrator.request_orchestrator import RequestOrchestratorImpl
from lightning_extractor.orchestrator.intent_analyzer import IntentAnalyzer
from lightning_extractor.orchestrator.pipeline_factory import PipelineFactory
from lightning_extractor.orchestrator.stream_manager import StreamManager


async def demo_persona_extraction():
    """Demo persona extraction with healthcare sector."""
    print("🚀 Lightning Data Extractor - Orchestrator Demo")
    print("=" * 60)
    
    # Create orchestrator with real components
    intent_analyzer = IntentAnalyzer()
    pipeline_factory = PipelineFactory()
    stream_manager = StreamManager()
    
    orchestrator = RequestOrchestratorImpl(
        intent_analyzer=intent_analyzer,
        pipeline_factory=pipeline_factory,
        stream_manager=stream_manager
    )
    
    # Create sample extraction request
    request = ExtractionRequest(
        extraction_intent=ExtractionIntent.PERSONA,
        target_sector=TargetSector.HEALTHCARE,
        extraction_instructions="Extract patient demographics and medical history for persona analysis",
        desired_output_schema={
            "name": "string",
            "age": "integer", 
            "gender": "string",
            "medical_conditions": "array",
            "medications": "array",
            "risk_factors": "array"
        },
        optional_output_schema={
            "insurance_provider": "string",
            "emergency_contact": "string",
            "preferred_language": "string"
        },
        data_sources=DataSources(
            structured_sources=[
                StructuredSource(
                    source_id="patient_records",
                    source_type=SourceType.CSV,
                    file_path="/data/patient_records.csv",
                    schema_hint={"patient_id": "string", "name": "string", "age": "integer"}
                ),
                StructuredSource(
                    source_id="medical_history",
                    source_type=SourceType.JSON,
                    file_path="/data/medical_history.json"
                )
            ],
            unstructured_sources=[
                UnstructuredSource(
                    source_id="doctor_notes",
                    source_type=SourceType.PDF,
                    file_path="/data/doctor_notes.pdf",
                    processing_hint="Medical notes with patient observations"
                )
            ]
        ),
        performance_requirements=PerformanceRequirements(
            max_processing_time=15,
            streaming_enabled=True,
            quality_threshold=0.85
        )
    )
    
    print(f"📋 Request Details:")
    print(f"   Intent: {request.extraction_intent}")
    print(f"   Sector: {request.target_sector}")
    print(f"   Data Sources: {len(request.data_sources.structured_sources)} structured, "
          f"{len(request.data_sources.unstructured_sources)} unstructured")
    print(f"   Output Schema: {len(request.desired_output_schema)} required fields, "
          f"{len(request.optional_output_schema)} optional fields")
    print()
    
    # Process request with streaming
    print("🔄 Processing Request (Streaming Results)...")
    print("-" * 40)
    
    result_count = 0
    async for result in orchestrator.process_request(request):
        result_count += 1
        
        print(f"📊 Result #{result_count}")
        print(f"   Request ID: {result.request_id}")
        print(f"   Status: {result.status}")
        print(f"   Execution Time: {result.execution_time:.2f}s")
        print(f"   Data Fields: {list(result.data.keys())}")
        print(f"   Validation: Complete={result.validation.is_complete}, "
              f"Quality={result.validation.quality_score:.2f}")
        
        if result.data:
            print(f"   Sample Data:")
            for field, value in list(result.data.items())[:3]:  # Show first 3 fields
                print(f"     {field}: {value}")
        
        print(f"   Sources Used: {result.sources_used}")
        print()
        
        # Show final result details
        if result.status == "complete":
            print("✅ Processing Complete!")
            print(f"   Total Fields Extracted: {len(result.data)}")
            print(f"   Final Quality Score: {result.validation.quality_score:.2f}")
            print(f"   Performance Met: {result.metadata.get('performance_met', 'Unknown')}")
            break
    
    print(f"📈 Summary: Processed {result_count} streaming results")


async def demo_unique_id_generation():
    """Demo unique ID generation capabilities."""
    print("\n🆔 Unique ID Generation Demo")
    print("=" * 40)
    
    orchestrator = RequestOrchestratorImpl(
        intent_analyzer=IntentAnalyzer(),
        pipeline_factory=PipelineFactory(),
        stream_manager=StreamManager()
    )
    
    # Generate multiple unique IDs
    ids = []
    for i in range(5):
        unique_id = orchestrator.generate_unique_id()
        ids.append(unique_id)
        print(f"ID #{i+1}: {unique_id}")
    
    # Verify uniqueness
    print(f"\n✅ All {len(ids)} IDs are unique: {len(set(ids)) == len(ids)}")
    
    # Show ID format
    sample_id = ids[0]
    parts = sample_id.split("-")
    print(f"\n📋 ID Format Analysis:")
    print(f"   Sample ID: {sample_id}")
    print(f"   Timestamp: {parts[0]} (milliseconds)")
    print(f"   UUID Component: {parts[1]} (8 hex chars)")


async def demo_intent_compatibility():
    """Demo intent-sector compatibility validation."""
    print("\n🔍 Intent-Sector Compatibility Demo")
    print("=" * 45)
    
    analyzer = IntentAnalyzer()
    
    # Test valid combinations
    valid_combinations = [
        (ExtractionIntent.PERSONA, TargetSector.HEALTHCARE),
        (ExtractionIntent.FINANCIAL_ANALYSIS, TargetSector.FINANCE),
        (ExtractionIntent.KNOWLEDGE_GRAPH, TargetSector.EDUCATION),
        (ExtractionIntent.CUSTOM, TargetSector.TECHNOLOGY)
    ]
    
    print("✅ Valid Combinations:")
    for intent, sector in valid_combinations:
        try:
            analyzer._validate_intent_sector_compatibility(intent, sector)
            print(f"   {intent.value} + {sector.value} ✓")
        except ValueError as e:
            print(f"   {intent.value} + {sector.value} ✗ ({e})")
    
    # Test invalid combinations
    invalid_combinations = [
        (ExtractionIntent.FINANCIAL_ANALYSIS, TargetSector.EDUCATION),
        (ExtractionIntent.KNOWLEDGE_GRAPH, TargetSector.FINANCE)
    ]
    
    print("\n❌ Invalid Combinations:")
    for intent, sector in invalid_combinations:
        try:
            analyzer._validate_intent_sector_compatibility(intent, sector)
            print(f"   {intent.value} + {sector.value} ✓ (unexpected)")
        except ValueError as e:
            print(f"   {intent.value} + {sector.value} ✗ (expected)")
    
    # Show compatibility matrix
    print("\n📊 Compatibility Matrix:")
    for intent in ExtractionIntent:
        compatible_sectors = analyzer.get_compatible_sectors(intent)
        sector_names = [s.value for s in compatible_sectors]
        print(f"   {intent.value}: {', '.join(sector_names)}")


async def main():
    """Run all demos."""
    try:
        await demo_persona_extraction()
        await demo_unique_id_generation()
        await demo_intent_compatibility()
        
        print("\n🎉 All demos completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())