"""
Verification script for Task 10: Output Synthesis & QA Agent.

This script verifies that:
1. The agent can be imported correctly
2. All tools are accessible
3. Basic functionality works
"""

import sys
import asyncio


def verify_imports():
    """Verify all imports work correctly."""
    print("Verifying imports...")
    
    try:
        from src.multi_agent_extractor.agents import (
            OutputSynthesisQAAgent,
            ValidatorTool,
            PIIDetectorTool,
        )
        print("✓ OutputSynthesisQAAgent imported successfully")
        print("✓ ValidatorTool imported successfully")
        print("✓ PIIDetectorTool imported successfully")
        return True
    except ImportError as e:
        print(f"✗ Import failed: {e}")
        return False


def verify_tools():
    """Verify tools can be instantiated and used."""
    print("\nVerifying tools...")
    
    try:
        from src.multi_agent_extractor.agents.output_synthesis_qa_agent import (
            ValidatorTool,
            PIIDetectorTool,
        )
        
        # Test ValidatorTool
        validator = ValidatorTool()
        result = validator.validate(
            data={"name": "Test", "age": 30},
            required_schema={"name": "string", "age": "int"},
            optional_schema={}
        )
        assert result.is_complete
        print("✓ ValidatorTool works correctly")
        
        # Test PIIDetectorTool
        pii_detector = PIIDetectorTool()
        findings = pii_detector.detect({
            "email": "test@example.com",
            "phone": "555-123-4567"
        })
        assert len(findings) == 2
        print("✓ PIIDetectorTool works correctly")
        
        return True
    except Exception as e:
        print(f"✗ Tool verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def verify_agent():
    """Verify agent can be instantiated and executed."""
    print("\nVerifying agent...")
    
    try:
        from src.multi_agent_extractor.agents import OutputSynthesisQAAgent
        from src.multi_agent_extractor.llm.factory import LLMProviderFactory
        from src.multi_agent_extractor.config.settings import get_config
        
        # Initialize agent
        config = get_config()
        llm_provider = LLMProviderFactory.create_provider(config.llm_provider)
        agent = OutputSynthesisQAAgent(llm_provider=llm_provider)
        print("✓ Agent instantiated successfully")
        
        # Test basic execution
        result = await agent.execute(
            request_id="verify-1",
            structured_output={"name": "Test User", "age": 25},
            unstructured_output={"email": "test@example.com"},
            desired_schema={"name": "string", "age": "int", "email": "string"},
            optional_schema={}
        )
        
        assert result.data["name"] == "Test User"
        assert result.data["age"] == 25
        assert result.data["email"] == "test@example.com"
        assert result.validation.is_complete
        assert len(result.confidence) == 3
        print("✓ Agent execution works correctly")
        
        # Test with PII
        agent_redact = OutputSynthesisQAAgent(
            llm_provider=llm_provider,
            redact_pii=True
        )
        result_pii = await agent_redact.execute(
            request_id="verify-2",
            structured_output={"contact": "Call 555-123-4567"},
            desired_schema={"contact": "string"}
        )
        assert "[REDACTED-PHONE]" in result_pii.data["contact"]
        print("✓ PII redaction works correctly")
        
        # Test feedback loop
        result_incomplete = await agent.execute(
            request_id="verify-3",
            structured_output={"name": "Test"},
            desired_schema={"name": "string", "email": "string", "phone": "string"},
            feedback_iteration=0
        )
        assert not result_incomplete.validation.is_complete
        assert result_incomplete.requires_feedback
        assert result_incomplete.feedback is not None
        print("✓ Feedback loop works correctly")
        
        return True
    except Exception as e:
        print(f"✗ Agent verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False


async def main():
    """Run all verification tests."""
    print("="*80)
    print("TASK 10 VERIFICATION: Output Synthesis & QA Agent")
    print("="*80)
    
    results = []
    
    # Run verifications
    results.append(("Imports", verify_imports()))
    results.append(("Tools", verify_tools()))
    results.append(("Agent", await verify_agent()))
    
    # Summary
    print("\n" + "="*80)
    print("VERIFICATION SUMMARY")
    print("="*80)
    
    all_passed = True
    for name, passed in results:
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{name}: {status}")
        if not passed:
            all_passed = False
    
    print("="*80)
    
    if all_passed:
        print("\n✓ All verifications passed! Task 10 is complete.")
        return 0
    else:
        print("\n✗ Some verifications failed. Please review the errors above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
