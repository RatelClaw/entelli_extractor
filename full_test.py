"""
End-to-end persona extraction test using the real multi-agent orchestrator.

This test demonstrates the complete pipeline with actual agents processing
real files (test.csv and person_pdf.pdf).
"""

import asyncio
import sys
import os
import json
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '.')))

from src.multi_agent_extractor.orchestrator import MultiAgentOrchestrator
from src.multi_agent_extractor.models.schemas import RequestSchema
from src.multi_agent_extractor.config.settings import get_config

# --- Configuration for Persona Extraction ---
REQUEST_ID = "persona-extraction-001"
USER_INTENT = "Extract a comprehensive user persona and context, including income details, from structured and unstructured files."

# Desired Schema: Required fields
DESIRED_SCHEMA = {
    "name": "string",
    "user_persona": "string",  # High-level summary of the user
    "user_context": "string",  # Detailed context
    "user_income_usd": "integer"
}

# Optional Schema: Additional fields
OPTIONAL_SCHEMA = {
    "occupation": "string",
    "marital_status": "string",
    "gender": "string",
    "key_interests": "list"
}

# File paths
STRUCTURED_DATA_PATH = "test.csv"
UNSTRUCTURED_DATA_PATH = "person_pdf.pdf"


async def run_persona_pipeline():
    """
    Run the end-to-end persona extraction pipeline using the real orchestrator.
    """
    print("\n" + "="*80)
    print(f"PERSONA EXTRACTION PIPELINE: {USER_INTENT}")
    print("="*80)
    
    # Verify files exist
    if not Path(STRUCTURED_DATA_PATH).exists():
        print(f"\n⚠️  WARNING: {STRUCTURED_DATA_PATH} not found")
    if not Path(UNSTRUCTURED_DATA_PATH).exists():
        print(f"\n⚠️  WARNING: {UNSTRUCTURED_DATA_PATH} not found")
    
    # Initialize orchestrator
    print("\nInitializing Multi-Agent Orchestrator...")
    config = get_config()
    orchestrator = MultiAgentOrchestrator(
        redact_pii=False,
        max_feedback_iterations=1
    )
    print(f"✓ Orchestrator initialized with LLM provider: {config.llm_provider}")
    
    # Create request
    request = RequestSchema(
        request_id=REQUEST_ID,
        user_intent=USER_INTENT,
        structured_input_file_paths_csv=[STRUCTURED_DATA_PATH],
        unstructured_input_file_paths=[UNSTRUCTURED_DATA_PATH],
        desired_output_schema=DESIRED_SCHEMA,
        optional_output_schema=OPTIONAL_SCHEMA
    )
    
    print("\nUser Request:")
    print(f"  Intent: {USER_INTENT}")
    print(f"  Required Fields: {list(DESIRED_SCHEMA.keys())}")
    print(f"  Optional Fields: {list(OPTIONAL_SCHEMA.keys())}")
    print(f"  Structured Input: {STRUCTURED_DATA_PATH}")
    print(f"  Unstructured Input: {UNSTRUCTURED_DATA_PATH}")
    
    # Execute pipeline
    print("\n" + "-"*80)
    print("EXECUTING MULTI-AGENT PIPELINE")
    print("-"*80)
    
    try:
        response = await orchestrator.execute_request(request)
        
        # Display results
        print("\n" + "="*80)
        print("PIPELINE EXECUTION COMPLETE")
        print("="*80)
        
        print(f"\nStatus: {response.status.value.upper()}")
        print(f"Request ID: {response.request_id}")
        
        print("\n" + "-"*80)
        print("EXTRACTED PERSONA DATA")
        print("-"*80)
        for key, value in response.output_data.items():
            print(f"  {key}: {value}")
        
        print("\n" + "-"*80)
        print("VALIDATION SUMMARY")
        print("-"*80)
        validation = response.metadata.get("validation", {})
        print(f"  Complete: {validation.get('complete', False)}")
        print(f"  Missing Required: {validation.get('missing_fields', [])}")
        print(f"  Populated Optional: {validation.get('populated_optional', [])}")
        
        if validation.get('quality_issues'):
            print(f"  Quality Issues: {validation['quality_issues']}")
        
        print("\n" + "-"*80)
        print("CONFIDENCE SCORES")
        print("-"*80)
        confidence_scores = response.metadata.get("confidence_scores", {})
        if confidence_scores:
            avg_confidence = sum(confidence_scores.values()) / len(confidence_scores)
            print(f"  Average Confidence: {avg_confidence:.2f}")
            for field, score in sorted(confidence_scores.items()):
                print(f"  {field}: {score:.2f}")
        
        print("\n" + "-"*80)
        print("DATA SOURCES")
        print("-"*80)
        sources = response.metadata.get("sources", {})
        for field, field_sources in sorted(sources.items()):
            print(f"  {field}: {', '.join(field_sources)}")
        
        print("\n" + "-"*80)
        print("EXECUTION METADATA")
        print("-"*80)
        exec_plan = response.metadata.get("execution_plan", {})
        print(f"  Pipelines: {exec_plan.get('pipelines', [])}")
        print(f"  Stages Executed: {exec_plan.get('stages_executed', 0)}")
        
        if response.errors:
            print("\n" + "-"*80)
            print("ERRORS")
            print("-"*80)
            for error in response.errors:
                print(f"  - {error}")
        
        print("\n" + "="*80)
        print("✓ Persona Extraction Pipeline Complete")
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
    await run_persona_pipeline()


if __name__ == "__main__":
    asyncio.run(main())



# verstion - 1


# import asyncio
# import sys
# import os
# import json
# from pathlib import Path

# # Add parent directory to path for imports
# sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# # Assuming these imports are correct based on your framework
# from src.multi_agent_extractor.agents import (
#     OutputSynthesisQAAgent,
#     # Placeholder for actual Structured/Unstructured Agents
#     # For a real run, you would import and use StructuredDataAgent
#     # and UnstructuredDataAgent (e.g., PDF Agent).
# )
# from src.multi_agent_extractor.llm.factory import LLMProviderFactory
# from src.multi_agent_extractor.config.settings import get_config

# # --- Configuration for this Specific Example ---
# REQUEST_ID = "persona-extraction-001"
# USER_INTENT = "Extract a comprehensive user persona and context, including income details, from structured and unstructured files."

# # Desired Schema: Required fields
# DESIRED_SCHEMA = {
#     "name": "string",
#     "user_persona": "string",  # High-level summary of the user (e.g., 'High-Value Tech Executive')
#     "user_context": "string",  # Detailed context (e.g., 'Works in tech, interested in finance and travel')
#     "user_income_usd": "integer"
# }

# # Optional Schema: Additional fields
# OPTIONAL_SCHEMA = {
#     "occupation": "string",
#     "marital_status": "string",
#     "gender": "string",
#     "key_interests": "list"
# }

# # File paths (Adjust these paths based on your actual setup)
# STRUCTURED_DATA_PATH = Path("test.csv")
# UNSTRUCTURED_DATA_PATH = Path("person_pdf.pdf") # Adjusted path assuming run from 'examples/'

# # --- Placeholder Simulation Functions ---

# async def simulate_structured_extraction():
#     """Simulate the Structured Data Agent extracting from the CSV."""
#     if not STRUCTURED_DATA_PATH.exists():
#         print(f"WARNING: Structured data file not found at {STRUCTURED_DATA_PATH}. Using dummy data.")
#         return {
#             "name": "Alex Johnson",
#             "occupation": "Senior Product Manager",
#             "user_income_usd": 150000,
#             "marital_status": "Married",
#             "gender": "Male"
#         }
    
#     # In a real scenario, the StructuredDataAgent would read the CSV.
#     # We use hardcoded data to ensure the example runs without a complex setup.
#     print(f"Simulating extraction from {STRUCTURED_DATA_PATH}...")
#     return {
#         "name": "Alex Johnson",
#         "occupation": "Senior Product Manager",
#         "user_income_usd": 150000,
#         "marital_status": "Married",
#         "gender": "Male"
#     }

# async def simulate_unstructured_extraction():
#     """Simulate the Unstructured Data Agent extracting from the PDF."""
#     if not UNSTRUCTURED_DATA_PATH.exists():
#         print(f"WARNING: Unstructured data file not found at {UNSTRUCTURED_DATA_PATH}. Using dummy data.")
#         # This data is what the LLM would infer from unstructured text
#         return {
#             "user_persona": "A high-earning, family-oriented tech executive focused on work-life balance.",
#             "user_context": "Alex is a Senior Product Manager in the tech industry. They are married and have reported a strong interest in technology trends, personal finance, and high-end travel based on their resume/document text.",
#             "key_interests": ["Technology Trends", "Personal Finance", "High-End Travel"]
#         }
    
#     # In a real scenario, the UnstructuredDataAgent (e.g., using a PDF-to-Text tool 
#     # and a powerful LLM like Gemini via GOOGLE_API_KEY) would read the PDF 
#     # to derive the 'user_persona' and 'user_context'.
#     print(f"Simulating extraction from {UNSTRUCTURED_DATA_PATH}...")
#     # For a *real* call using your GOOGLE_API_KEY, you would instantiate an agent
#     # and call its execute method here. For this example, we mock the output.
#     return {
#         "user_persona": "A high-earning, family-oriented tech executive focused on work-life balance.",
#         "user_context": "Alex is a Senior Product Manager in the tech industry. They are married and have reported a strong interest in technology trends, personal finance, and high-end travel based on their resume/document text.",
#         "key_interests": ["Technology Trends", "Personal Finance", "High-End Travel"]
#     }


# async def run_persona_pipeline():
#     """
#     Orchestrate the end-to-end persona extraction pipeline.
#     """
#     print("\n" + "="*80)
#     print(f"PERSONA EXTRACTION PIPELINE: {USER_INTENT}")
#     print("="*80)
    
#     # Initialize
#     config = get_config()
#     llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
#     synthesis_agent = OutputSynthesisQAAgent(
#         llm_provider=llm_provider,
#         redact_pii=False, # Assuming PII redaction is not needed for persona data
#         max_feedback_iterations=1
#     )
    
#     print("\nUser Request:")
#     print(f"  Intent: {USER_INTENT}")
#     print(f"  Required Fields: {list(DESIRED_SCHEMA.keys())}")
#     print(f"  Optional Fields: {list(OPTIONAL_SCHEMA.keys())}")
    
#     # Stage 1: Structured Data Pipeline
#     print("\n" + "-"*80)
#     print("STAGE 1: Structured Data Extraction (CSV)")
#     print("-"*80)
#     structured_output = await simulate_structured_extraction()
#     print("Structured data extracted (Simulated):")
#     print(json.dumps(structured_output, indent=2))
    
#     # Stage 2: Unstructured Data Pipeline
#     print("\n" + "-"*80)
#     print("STAGE 2: Unstructured Data Extraction (PDF)")
#     print("-"*80)
#     unstructured_output = await simulate_unstructured_extraction()
#     print("Unstructured data extracted (Simulated):")
#     print(json.dumps(unstructured_output, indent=2))
    
#     # Stage 3: Output Synthesis & QA
#     print("\n" + "-"*80)
#     print("STAGE 3: Output Synthesis & Quality Assurance")
#     print("-"*80)
    
#     result = await synthesis_agent.execute(
#         request_id=REQUEST_ID,
#         structured_output=structured_output,
#         unstructured_output=unstructured_output,
#         desired_schema=DESIRED_SCHEMA,
#         optional_schema=OPTIONAL_SCHEMA,
#         feedback_iteration=0
#     )
    
#     print("\nSynthesized Final Persona Output:")
#     print("="*40)
#     for key, value in result.data.items():
#         print(f"  {key}: {value}")
#     print("="*40)

#     print("\nValidation Summary:")
#     print(f"  Complete: {result.validation.is_complete}")
#     print(f"  Missing Required: {result.validation.missing_required_fields}")
#     print(f"  Average Confidence: {sum(result.confidence.values()) / len(result.confidence):.2f}")
    
#     print("\nData Sources:")
#     for field, sources in sorted(result.sources.items()):
#         print(f"  {field}: {', '.join(sources)}")
        
#     print("\n" + "="*80)
#     print("✓ Persona Extraction Pipeline Complete")
#     print("="*80)

# async def main():
#     await run_persona_pipeline()

# if __name__ == "__main__":
#     # Ensure the 'data' directory exists for the CSV file
#     Path("data").mkdir(exist_ok=True) 
    
#     # Note: To run this for real, ensure your GOOGLE_API_KEY is in your .env 
#     # and that your 'src' agents are configured to use the LLMProviderFactory 
#     # to instantiate the Gemini model for the unstructured extraction and synthesis.
#     asyncio.run(main())