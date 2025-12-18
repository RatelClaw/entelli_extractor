#!/usr/bin/env python3
"""
Demo script showing LLM provider system usage.

This script demonstrates how to use the LLM provider factory,
model selector, and OpenRouter provider for various tasks.
"""

import asyncio
import os
from lightning_extractor.core.config import Settings
from lightning_extractor.llm.factory import LLMProviderFactory
from lightning_extractor.llm.model_selector import TaskType, TaskComplexity, SpeedRequirement


async def demo_llm_provider_system():
    """Demonstrate the LLM provider system."""
    
    print("🚀 Lightning Data Extractor - LLM Provider Demo")
    print("=" * 50)
    
    # Check if API key is configured
    if not os.getenv("OPENROUTER_API_KEY"):
        print("⚠️  Warning: OPENROUTER_API_KEY not set in environment")
        print("   This demo will show the system structure but won't make real API calls")
        print()
    
    try:
        # Initialize settings and factory
        settings = Settings()
        factory = LLMProviderFactory(settings)
        
        print("1. 📋 Listing available providers...")
        available_providers = await factory.get_available_providers()
        print(f"   Available providers: {available_providers}")
        print()
        
        print("2. 🏭 Getting default provider...")
        provider = await factory.get_provider()
        print(f"   Default provider: {provider.provider_name}")
        print(f"   Provider available: {provider.is_available}")
        print()
        
        print("3. 🎯 Model selection examples...")
        
        # Text generation task
        print("   📝 Text Generation Task:")
        provider, model = await factory.select_optimal_provider(
            task_type=TaskType.TEXT_GENERATION,
            complexity=TaskComplexity.MEDIUM,
            speed_requirement=SpeedRequirement.FAST
        )
        print(f"      Selected: {model} from {provider.provider_name}")
        
        # Embedding task
        print("   🔍 Embedding Task:")
        provider, model = await factory.select_optimal_provider(
            task_type=TaskType.EMBEDDING,
            complexity=TaskComplexity.LOW,
            speed_requirement=SpeedRequirement.REAL_TIME
        )
        print(f"      Selected: {model} from {provider.provider_name}")
        
        # Intent analysis task
        print("   🧠 Intent Analysis Task:")
        provider, model = await factory.select_optimal_provider(
            task_type=TaskType.INTENT_ANALYSIS,
            complexity=TaskComplexity.LOW,
            speed_requirement=SpeedRequirement.FAST
        )
        print(f"      Selected: {model} from {provider.provider_name}")
        print()
        
        print("4. 📊 Model recommendations...")
        from lightning_extractor.llm.model_selector import TaskRequirements
        
        requirements = TaskRequirements(
            task_type=TaskType.SCHEMA_ANALYSIS,
            complexity=TaskComplexity.HIGH,
            speed_requirement=SpeedRequirement.STANDARD
        )
        
        recommendations = factory.model_selector.get_model_recommendations(
            requirements, available_providers, top_k=3
        )
        
        print(f"   Top 3 models for schema analysis:")
        for i, (score, provider_name, model_name) in enumerate(recommendations, 1):
            print(f"      {i}. {model_name} (score: {score:.3f})")
        print()
        
        print("5. 🏥 Health check...")
        health = await factory.health_check()
        for provider_name, is_healthy in health.items():
            status = "✅ Healthy" if is_healthy else "❌ Unhealthy"
            print(f"   {provider_name}: {status}")
        print()
        
        # Only demonstrate API calls if API key is available
        if os.getenv("OPENROUTER_API_KEY"):
            print("6. 🔥 Live API demonstration...")
            
            try:
                # Get OpenRouter provider
                openrouter = await factory.get_provider("openrouter")
                
                # Test intent analysis
                print("   🧠 Testing intent analysis...")
                intent_result = await openrouter.analyze_intent(
                    "Extract user demographics and preferences from customer survey data"
                )
                print(f"      Intent: {intent_result.get('intent', 'unknown')}")
                print(f"      Sector: {intent_result.get('sector', 'unknown')}")
                print(f"      Confidence: {intent_result.get('confidence', 0.0):.2f}")
                print()
                
                # Test text generation (short prompt to minimize cost)
                print("   📝 Testing text generation...")
                response = await openrouter.generate(
                    "Explain data extraction in one sentence.",
                    max_tokens=50,
                    temperature=0.3
                )
                print(f"      Response: {response[:100]}...")
                print()
                
                # Test embedding generation
                print("   🔍 Testing embedding generation...")
                embedding = await openrouter.embed("data extraction system")
                print(f"      Embedding dimension: {len(embedding)}")
                print(f"      First 5 values: {embedding[:5]}")
                print()
                
            except Exception as e:
                print(f"   ⚠️  API call failed: {e}")
                print("   This might be due to API key issues or network problems")
                print()
        
        print("7. 📋 Available models...")
        try:
            openrouter = await factory.get_provider("openrouter")
            models = await openrouter.get_available_models()
            
            for category, model_list in models.items():
                print(f"   {category.title()}: {len(model_list)} models")
                if model_list:
                    print(f"      Examples: {', '.join(model_list[:3])}")
            print()
            
        except Exception as e:
            print(f"   ⚠️  Could not fetch models: {e}")
            print()
        
        print("✅ Demo completed successfully!")
        
        # Cleanup
        if hasattr(provider, 'close'):
            await provider.close()
            
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Main entry point."""
    print("Starting LLM Provider Demo...")
    print("Make sure you have OPENROUTER_API_KEY set in your environment for full demo")
    print()
    
    asyncio.run(demo_llm_provider_system())


if __name__ == "__main__":
    main()