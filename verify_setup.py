#!/usr/bin/env python3
"""Verification script to test the project setup."""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def verify_imports():
    """Verify all core modules can be imported."""
    print("Verifying imports...")
    
    try:
        from multi_agent_extractor.config import SystemConfig, get_config
        print("✓ Config module imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import config module: {e}")
        return False
    
    try:
        from multi_agent_extractor.llm import LLMProvider, GeminiProvider, LLMProviderFactory
        print("✓ LLM module imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import LLM module: {e}")
        return False
    
    return True


def verify_config():
    """Verify configuration system works."""
    print("\nVerifying configuration system...")
    
    try:
        from multi_agent_extractor.config import SystemConfig
        
        # Test with default values
        config = SystemConfig(
            llm_provider="gemini",
            gemini_api_key="test_key_for_verification"
        )
        
        print(f"✓ Config created with provider: {config.llm_provider}")
        print(f"✓ Redis URL: {config.redis_url}")
        print(f"✓ Max concurrent agents: {config.max_concurrent_agents}")
        print(f"✓ Log level: {config.log_level}")
        
        # Test validation
        config.validate_provider_config()
        print("✓ Config validation passed")
        
        return True
    except Exception as e:
        print(f"✗ Config verification failed: {e}")
        return False


def verify_llm_factory():
    """Verify LLM provider factory works."""
    print("\nVerifying LLM provider factory...")
    
    try:
        from multi_agent_extractor.llm import LLMProviderFactory, GeminiProvider
        from multi_agent_extractor.config import SystemConfig
        
        # Test factory with Gemini
        config = SystemConfig(
            llm_provider="gemini",
            gemini_api_key="test_key_for_verification"
        )
        
        provider = LLMProviderFactory.create_provider(config=config)
        print(f"✓ Created provider: {provider.get_provider_name()}")
        print(f"✓ Provider type: {type(provider).__name__}")
        
        assert isinstance(provider, GeminiProvider), "Provider should be GeminiProvider"
        print("✓ Provider instance verification passed")
        
        # Test error handling
        try:
            bad_config = SystemConfig(llm_provider="gemini", gemini_api_key=None)
            LLMProviderFactory.create_provider(config=bad_config)
            print("✗ Should have raised ValueError for missing API key")
            return False
        except ValueError as e:
            print(f"✓ Correctly raised error for missing API key: {str(e)[:50]}...")
        
        return True
    except Exception as e:
        print(f"✗ LLM factory verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_directory_structure():
    """Verify project directory structure."""
    print("\nVerifying directory structure...")
    
    required_dirs = [
        "src/multi_agent_extractor",
        "src/multi_agent_extractor/agents",
        "src/multi_agent_extractor/api",
        "src/multi_agent_extractor/config",
        "src/multi_agent_extractor/llm",
        "src/multi_agent_extractor/models",
        "src/multi_agent_extractor/tools",
        "src/multi_agent_extractor/utils",
    ]
    
    required_files = [
        "pyproject.toml",
        ".env.example",
        ".gitignore",
        "README.md",
        "src/multi_agent_extractor/__init__.py",
        "src/multi_agent_extractor/config/settings.py",
        "src/multi_agent_extractor/llm/provider.py",
        "src/multi_agent_extractor/llm/gemini_provider.py",
        "src/multi_agent_extractor/llm/factory.py",
    ]
    
    all_exist = True
    
    for dir_path in required_dirs:
        if os.path.isdir(dir_path):
            print(f"✓ Directory exists: {dir_path}")
        else:
            print(f"✗ Directory missing: {dir_path}")
            all_exist = False
    
    for file_path in required_files:
        if os.path.isfile(file_path):
            print(f"✓ File exists: {file_path}")
        else:
            print(f"✗ File missing: {file_path}")
            all_exist = False
    
    return all_exist


def main():
    """Run all verification checks."""
    print("=" * 60)
    print("Multi-Agent Data Extractor - Setup Verification")
    print("=" * 60)
    
    results = []
    
    results.append(("Directory Structure", verify_directory_structure()))
    results.append(("Module Imports", verify_imports()))
    results.append(("Configuration System", verify_config()))
    results.append(("LLM Provider Factory", verify_llm_factory()))
    
    print("\n" + "=" * 60)
    print("Verification Summary")
    print("=" * 60)
    
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{name}: {status}")
    
    all_passed = all(result[1] for result in results)
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓ All verifications passed! Setup is complete.")
        print("\nNext steps:")
        print("1. Copy .env.example to .env and add your API keys")
        print("2. Install dependencies: pip install -e .")
        print("3. Start implementing the next task in the spec")
    else:
        print("✗ Some verifications failed. Please review the errors above.")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
