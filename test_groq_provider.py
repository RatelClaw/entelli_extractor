"""Test script to verify Groq LLM provider functionality."""

import asyncio
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from multi_agent_extractor.llm import LLMProviderFactory
from multi_agent_extractor.config import get_config


async def test_groq_provider():
    """Test the Groq provider initialization and basic functionality."""
    print("=" * 60)
    print("Testing Groq LLM Provider")
    print("=" * 60)
    
    try:
        # Get config and create provider
        print("\n1. Loading configuration...")
        config = get_config()
        print(f"   ✓ LLM Provider: {config.llm_provider}")
        print(f"   ✓ Groq API Key: {'*' * 20}{config.groq_api_key[-10:] if config.groq_api_key else 'NOT SET'}")
        
        print("\n2. Creating Groq provider...")
        provider = LLMProviderFactory.create_provider("groq", config)
        print(f"   ✓ Provider created: {provider.get_provider_name()}")
        
        print("\n3. Testing text generation...")
        prompt = "Hello! Please respond with a brief greeting."
        response = await provider.generate(prompt, temperature=0.7, max_tokens=100)
        print(f"   ✓ Prompt: {prompt}")
        print(f"   ✓ Response: {response}")
        
        print("\n4. Testing intent analysis...")
        user_intent = "Extract customer names and email addresses from a CSV file"
        output_schema = {
            "customers": [
                {
                    "name": "string",
                    "email": "string"
                }
            ]
        }
        analysis = await provider.analyze_intent(user_intent, output_schema)
        print(f"   ✓ Intent: {user_intent}")
        print(f"   ✓ Analysis:")
        print(f"      - Objectives: {analysis.get('objectives', [])}")
        print(f"      - Complexity: {analysis.get('complexity', 'unknown')}")
        print(f"      - Data Types: {analysis.get('required_data_types', [])}")
        
        print("\n" + "=" * 60)
        print("✅ All tests passed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(test_groq_provider())
