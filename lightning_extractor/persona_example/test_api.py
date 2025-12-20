#!/usr/bin/env python3
"""
Quick test script to verify the consolidated persona extraction system works.
"""

import asyncio
import requests
import json
from pathlib import Path

async def test_api():
    """Test the API with the sample PDF."""
    
    print("🧪 Testing Persona Extraction API")
    print("=" * 50)
    
    # Test health endpoint
    print("1. Testing health endpoint...")
    try:
        response = requests.get("http://localhost:8000/health")
        if response.status_code == 200:
            health = response.json()
            print(f"   ✅ API is healthy (v{health['version']})")
        else:
            print(f"   ❌ Health check failed: {response.status_code}")
            return
    except Exception as e:
        print(f"   ❌ Cannot connect to API: {e}")
        print("   💡 Make sure to run: ./start_server.sh")
        return
    
    # Test file extraction
    print("\n2. Testing file extraction...")
    pdf_file = Path("person_pdf.pdf")
    
    if not pdf_file.exists():
        print(f"   ❌ Test file not found: {pdf_file}")
        return
    
    try:
        with open(pdf_file, 'rb') as f:
            files = {'file': (pdf_file.name, f, 'application/pdf')}
            data = {'user_id': 'test_api_user'}
            
            print(f"   📤 Uploading {pdf_file.name}...")
            response = requests.post(
                "http://localhost:8000/extract",
                files=files,
                data=data,
                timeout=30
            )
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Extraction successful!")
            
            # Show key results
            if result.get('success'):
                persona = result.get('persona', {})
                context = result.get('context', {})
                metadata = result.get('metadata', {})
                
                print(f"\n   📊 Results Summary:")
                print(f"   • Extraction Method: {metadata.get('extraction_method', 'unknown')}")
                print(f"   • LLM Provider: {metadata.get('llm_provider', 'unknown')}")
                print(f"   • Processing Time: {metadata.get('api_processing_time', 'unknown')}s")
                
                if persona.get('demographics'):
                    demo = persona['demographics']
                    print(f"   • Age: {demo.get('age_group', 'N/A')}")
                    print(f"   • Occupation: {demo.get('occupation', 'N/A')}")
                    print(f"   • Location: {demo.get('location', 'N/A')}")
                
                if context.get('goals'):
                    goals = context['goals'][:2]  # First 2 goals
                    print(f"   • Goals: {', '.join(goals)}")
                
                print(f"\n   🎯 Full extraction completed successfully!")
                
            else:
                print(f"   ❌ Extraction failed: {result.get('error', 'Unknown error')}")
        else:
            print(f"   ❌ API request failed: {response.status_code}")
            print(f"   Response: {response.text[:200]}...")
            
    except Exception as e:
        print(f"   ❌ Test failed: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Test completed!")
    print("💡 Open http://localhost:8000 to use the web interface")

if __name__ == "__main__":
    asyncio.run(test_api())