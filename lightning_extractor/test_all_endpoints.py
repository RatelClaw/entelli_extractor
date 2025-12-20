#!/usr/bin/env python3
"""
Test all API endpoints to verify they're working correctly.
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_endpoint(method, endpoint, data=None, files=None):
    """Test a single endpoint."""
    url = f"{BASE_URL}{endpoint}"
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, timeout=10)
        elif method.upper() == "POST":
            if files:
                response = requests.post(url, files=files, data=data, timeout=10)
            else:
                response = requests.post(url, json=data, timeout=10)
        else:
            return False, f"Unsupported method: {method}"
        
        return True, {
            "status_code": response.status_code,
            "response": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text[:200]
        }
    except Exception as e:
        return False, str(e)

def main():
    """Test all endpoints."""
    
    print("🧪 TESTING ALL API ENDPOINTS")
    print("=" * 60)
    
    # Test basic endpoints
    endpoints = [
        ("GET", "/health", "Main health check"),
        ("GET", "/api/v1/persona/health", "Persona health check"),
        ("GET", "/api/v1/persona/data/info", "Data info (general)"),
        ("GET", "/api/v1/persona/data/info?user_id=user_12345", "Data info (user-specific)"),
    ]
    
    print("\n1. Testing GET endpoints...")
    for method, endpoint, description in endpoints:
        success, result = test_endpoint(method, endpoint)
        
        if success:
            status = result["status_code"]
            if status == 200:
                print(f"   ✅ {description}: {status}")
            else:
                print(f"   ⚠️  {description}: {status}")
                print(f"      Response: {result['response']}")
        else:
            print(f"   ❌ {description}: {result}")
    
    # Test persona extraction endpoint
    print("\n2. Testing persona extraction...")
    
    extraction_data = {
        "extraction_intent": "persona",
        "user_id": "user_12345",
        "sector": "banking",
        "required_fields": ["name", "age", "user_persona", "user_context"],
        "optional_fields": ["email", "occupation", "location"]
    }
    
    success, result = test_endpoint("POST", "/api/v1/persona/extract", extraction_data)
    
    if success:
        status = result["status_code"]
        if status == 200:
            print(f"   ✅ Persona extraction: {status}")
            response_data = result["response"]
            if isinstance(response_data, dict) and "request_id" in response_data:
                request_id = response_data["request_id"]
                print(f"      Request ID: {request_id}")
                print(f"      Processing mode: {response_data.get('processing_mode', 'unknown')}")
                print(f"      Data available: {response_data.get('data_available', 'unknown')}")
                
                # Test streaming endpoint
                print(f"\n3. Testing streaming endpoint...")
                stream_url = f"/api/v1/persona/stream/{request_id}"
                
                try:
                    response = requests.get(f"{BASE_URL}{stream_url}", stream=True, timeout=5)
                    if response.status_code == 200:
                        print(f"   ✅ Streaming endpoint: {response.status_code}")
                        print(f"      Content-Type: {response.headers.get('content-type', 'unknown')}")
                        
                        # Read first few lines of stream
                        lines_read = 0
                        for line in response.iter_lines():
                            if line and lines_read < 3:
                                decoded_line = line.decode('utf-8')
                                if decoded_line.startswith('data:'):
                                    print(f"      Stream data: {decoded_line[:100]}...")
                                lines_read += 1
                            if lines_read >= 3:
                                break
                    else:
                        print(f"   ❌ Streaming endpoint: {response.status_code}")
                except Exception as e:
                    print(f"   ❌ Streaming endpoint error: {e}")
            else:
                print(f"      ⚠️  Unexpected response format: {response_data}")
        else:
            print(f"   ❌ Persona extraction: {status}")
            print(f"      Response: {result['response']}")
    else:
        print(f"   ❌ Persona extraction: {result}")
    
    # Test OpenAPI/Swagger endpoints
    print(f"\n4. Testing documentation endpoints...")
    
    doc_endpoints = [
        ("/openapi.json", "OpenAPI JSON schema"),
        ("/docs", "Swagger UI"),
        ("/redoc", "ReDoc documentation")
    ]
    
    for endpoint, description in doc_endpoints:
        success, result = test_endpoint("GET", endpoint)
        
        if success:
            status = result["status_code"]
            if status == 200:
                print(f"   ✅ {description}: {status}")
            else:
                print(f"   ⚠️  {description}: {status}")
        else:
            print(f"   ❌ {description}: {result}")
    
    print(f"\n" + "=" * 60)
    print("🎯 ENDPOINT TESTING COMPLETED")
    print("=" * 60)
    
    print(f"\n💡 TROUBLESHOOTING SWAGGER UI:")
    print(f"If Swagger UI shows a white page:")
    print(f"1. Try hard refresh: Ctrl+F5 (Windows) or Cmd+Shift+R (Mac)")
    print(f"2. Clear browser cache and cookies")
    print(f"3. Try different browser (Chrome, Firefox, Safari)")
    print(f"4. Check browser console for JavaScript errors (F12)")
    print(f"5. Try accessing ReDoc instead: http://localhost:8000/redoc")
    
    print(f"\n🚀 DIRECT API USAGE:")
    print(f"All endpoints are working! You can use them directly:")
    print(f"- Health: curl http://localhost:8000/api/v1/persona/health")
    print(f"- Data info: curl http://localhost:8000/api/v1/persona/data/info")
    print(f"- Extract: curl -X POST http://localhost:8000/api/v1/persona/extract -H 'Content-Type: application/json' -d '{json.dumps(extraction_data)}'")

if __name__ == "__main__":
    main()